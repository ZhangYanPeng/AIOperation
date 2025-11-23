"""
知识库API路由
"""
import os
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.models.database import get_session, User
# from app.api.v1.auth import get_current_user  # 已移除认证
from app.core.logging import get_logger
from app.services.vector.vector_service import get_vector_service, EnhancedVectorService as VectorService
from app.core.config import settings
from app.middleware.auth import require_auth

router = APIRouter()
logger = get_logger(__name__)


class DocumentUploadResponse(BaseModel):
    """文档上传响应模型"""
    document_id: str
    filename: str
    size: int
    upload_time: datetime
    status: str


class DocumentInfo(BaseModel):
    """文档信息模型"""
    document_id: str
    filename: str
    size: int
    upload_time: datetime
    user_id: str
    status: str
    chunk_count: int = 0


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    top_k: int = Field(default=10, description="返回结果数量")
    threshold: float = Field(default=0.7, description="相似度阈值")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="过滤条件")


class SearchResult(BaseModel):
    """搜索结果模型"""
    content: str
    score: float
    document_id: str
    filename: str
    chunk_id: str
    metadata: Dict[str, Any]


class DocumentUpdateRequest(BaseModel):
    """文档更新请求模型"""
    title: Optional[str] = Field(None, description="文档标题")
    category: Optional[str] = Field(None, description="文档分类")
    tags: Optional[List[str]] = Field(None, description="文档标签")


@router.post("/documents/upload", response_model=Dict[str, Any])
async def upload_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    category: Optional[str] = Form("general"),
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """上传知识库文档"""
    try:
        # 检查文件类型
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名不能为空")
        
        file_ext = os.path.splitext(file.filename)[1].lower().lstrip('.')
        if file_ext not in settings.files.allowed_file_types:
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型: {file_ext}"
            )
        
        # 检查文件大小
        content = await file.read()
        if len(content) > settings.files.max_upload_size:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制: {len(content)} > {settings.files.max_upload_size}"
            )
        
        # 生成文档ID
        document_id = str(uuid.uuid4())
        
        # 保存文件
        upload_dir = settings.files.upload_dir
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, f"{document_id}_{file.filename}")
        with open(file_path, "wb") as f:
            f.write(content)
        
        logger.info(f"Document uploaded: {file.filename}")
        
        # 上传到向量数据库
        success = await vector_service.add_document(
            document_id=document_id,
            file_path=file_path,
            filename=file.filename,
            metadata={
                "user_id": "anonymous",
                "username": "anonymous",
                "description": description or "",
                "category": category,
                "upload_time": datetime.now().isoformat(),
                "file_size": len(content),
                "file_type": file_ext
            }
        )
        
        if success:
            return {
                "code": 200,
                "message": "文档上传成功",
                "data": {
                    "document_id": document_id,
                    "filename": file.filename,
                    "size": len(content),
                    "upload_time": datetime.now().isoformat(),
                    "status": "uploaded"
                }
            }
        else:
            # 删除已保存的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(status_code=500, detail="文档上传失败")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=Dict[str, Any])
async def get_documents(
    page: int = Query(1, description="页码"),
    page_size: int = Query(20, description="每页数量"),
    category: Optional[str] = Query(None, description="类别过滤"),
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """获取知识库文档列表"""
    try:
        documents = await vector_service.list_documents(
            user_id="anonymous",
            page=page,
            page_size=page_size,
            category=category
        )
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "documents": documents,
                "page": page,
                "page_size": page_size,
                "total": len(documents)
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}", response_model=Dict[str, Any])
async def get_document(
    document_id: str,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """获取文档详情"""
    try:
        document = await vector_service.get_document(document_id)
        
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 检查权限
        if document.get("metadata", {}).get("user_id") != "anonymous":
            raise HTTPException(status_code=403, detail="没有权限访问此文档")
        
        return {
            "code": 200,
            "message": "success",
            "data": document
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """下载文档"""
    from fastapi.responses import FileResponse
    import os
    
    try:
        # 获取文档信息
        document = await vector_service.get_document(document_id)
        
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 检查权限
        if document.get("metadata", {}).get("user_id") != "anonymous":
            raise HTTPException(status_code=403, detail="没有权限下载此文档")
        
        # 构建文件路径
        filename = document.get("filename", "")
        if not filename:
            raise HTTPException(status_code=404, detail="文件名不存在")
            
        file_path = os.path.join(settings.files.upload_dir, f"{document_id}_{filename}")
        
        # 检查文件是否存在
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="源文件不存在")
        
        logger.info(f"Document downloaded: {document_id}")
        
        # 返回文件响应
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type='application/octet-stream'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/documents/{document_id}", response_model=Dict[str, Any])
async def update_document(
    document_id: str,
    update_data: DocumentUpdateRequest,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """更新文档信息"""
    try:
        # 检查文档是否存在
        document = await vector_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 检查权限
        if document.get("metadata", {}).get("user_id") != "anonymous":
            raise HTTPException(status_code=403, detail="没有权限修改此文档")
        
        # 准备更新数据
        metadata = document.get("metadata", {})
        updated_fields = []
        
        if update_data.title is not None:
            metadata["title"] = update_data.title
            updated_fields.append("title")
        
        if update_data.category is not None:
            metadata["category"] = update_data.category
            updated_fields.append("category")
        
        if update_data.tags is not None:
            metadata["tags"] = update_data.tags
            updated_fields.append("tags")
        
        if not updated_fields:
            raise HTTPException(status_code=400, detail="没有提供有效的更新字段")
        
        # 更新文档元数据
        metadata["updated_at"] = datetime.now().isoformat()
        success = await vector_service.update_document_metadata(document_id, metadata)
        
        if success:
            logger.info(f"Document {document_id} updated: {updated_fields}")
            return {
                "code": 200,
                "message": "文档信息更新成功",
                "data": {
                    "document_id": document_id,
                    "updated_fields": updated_fields,
                    "updated_at": metadata["updated_at"]
                }
            }
        else:
            raise HTTPException(status_code=500, detail="文档更新失败")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/{document_id}", response_model=Dict[str, Any])
async def delete_document(
    document_id: str,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """删除文档"""
    try:
        # 检查文档是否存在和权限
        document = await vector_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        if document.get("metadata", {}).get("user_id") != "anonymous":
            raise HTTPException(status_code=403, detail="没有权限删除此文档")
        
        # 删除文档
        success = await vector_service.delete_document(document_id)
        
        if success:
            # 删除本地文件
            filename = document.get("filename", "")
            if filename:
                file_path = os.path.join(settings.files.upload_dir, f"{document_id}_{filename}")
                if os.path.exists(file_path):
                    os.remove(file_path)
            
            logger.info(f"Document deleted: {document_id}")
            
            return {
                "code": 200,
                "message": "文档删除成功",
                "data": {"document_id": document_id}
            }
        else:
            raise HTTPException(status_code=500, detail="文档删除失败")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search", response_model=Dict[str, Any])
async def search_documents(
    request: SearchRequest,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """搜索知识库文档"""
    try:
        # 添加用户过滤条件
        filters = request.filters or {}
        filters["user_id"] = "anonymous"
        
        results = await vector_service.search(
            query=request.query,
            top_k=request.top_k,
            threshold=request.threshold,
            filters=filters
        )
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "query": request.query,
                "results": results,
                "total": len(results)
            }
        }
        
    except Exception as e:
        logger.error(f"Document search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=Dict[str, Any])
async def get_knowledge_stats(
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """获取知识库统计信息"""
    try:
        stats = await vector_service.get_stats(user_id="anonymous")
        
        return {
            "code": 200,
            "message": "success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get knowledge stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories", response_model=Dict[str, Any])
async def get_knowledge_categories(
    db: AsyncSession = Depends(get_session)
):
    """获取知识库分类列表"""
    try:
        from app.models.database.knowledge import KnowledgeCategory
        
        # 根据设计规范返回5个标准分类
        categories = [
            {
                "name": KnowledgeCategory.DIAGNOSIS_KNOWLEDGE.value,
                "display_name": "诊断知识库",
                "description": "系统故障诊断相关的知识和解决方案"
            },
            {
                "name": KnowledgeCategory.EXECUTION_KNOWLEDGE.value,
                "display_name": "执行知识库",
                "description": "API执行和操作指导相关知识"
            },
            {
                "name": KnowledgeCategory.KNOWLEDGE_MANAGEMENT.value,
                "display_name": "知识管理库",
                "description": "知识管理和组织方法相关知识"
            },
            {
                "name": KnowledgeCategory.ANALYSIS_KNOWLEDGE.value,
                "display_name": "分析知识库",
                "description": "数据分析和性能监控相关知识"
            },
            {
                "name": KnowledgeCategory.CLASSIFICATION_KNOWLEDGE.value,
                "display_name": "问题分类知识库",
                "description": "问题类型分类和识别规则相关知识"
            }
        ]
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "categories": [cat["name"] for cat in categories],  # 前端只需要名称列表
                "category_details": categories  # 详细信息供需要时使用
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get knowledge categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tags", response_model=Dict[str, Any])
async def get_knowledge_tags(
    db: AsyncSession = Depends(get_session)
):
    """获取知识库标签列表"""
    try:
        # 返回常用标签
        tags = [
            "linux", "windows", "network", "database", 
            "application", "hardware", "api", "documentation",
            "troubleshooting", "monitoring", "security", "performance"
        ]
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "tags": tags
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get knowledge tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/{document_id}/reindex", response_model=Dict[str, Any])
async def reindex_document(
    document_id: str,
    vector_service: VectorService = Depends(get_vector_service),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """重新索引文档"""
    try:
        # 检查文档是否存在和权限
        document = await vector_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        if document.get("metadata", {}).get("user_id") != "anonymous":
            raise HTTPException(status_code=403, detail="没有权限重新索引此文档")
        
        # 重新索引
        filename = document.get("filename", "")
        file_path = os.path.join(settings.files.upload_dir, f"{document_id}_{filename}")
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="源文件不存在")
        
        success = await vector_service.reindex_document(document_id, file_path)
        
        if success:
            return {
                "code": 200,
                "message": "文档重新索引成功",
                "data": {"document_id": document_id}
            }
        else:
            raise HTTPException(status_code=500, detail="文档重新索引失败")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reindex document: {e}")
        raise HTTPException(status_code=500, detail=str(e))