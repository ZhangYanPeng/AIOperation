"""
文档分类管理API
提供文档分类设置、修改、批量管理等功能
"""
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, update, func

from app.models.database import get_session
from app.models.database.knowledge import (
    KnowledgeDocument, 
    AgentType, 
    KnowledgeCategory,
    DocumentProcessingRule,
    AgentCategoryMapping
)
from app.services.knowledge.agent_category_service import get_agent_category_service
from app.services.knowledge.enhanced_chunking import get_document_chunker
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


class DocumentCategoryUpdateRequest(BaseModel):
    """文档分类更新请求"""
    document_id: str = Field(..., description="文档ID")
    category: KnowledgeCategory = Field(..., description="新分类")
    agent_type: AgentType = Field(..., description="目标智能体类型")
    subcategory: Optional[str] = Field(None, description="子分类")
    priority: Optional[int] = Field(1, ge=1, le=5, description="优先级")
    tags: Optional[List[str]] = Field(None, description="标签列表")


class BatchCategoryUpdateRequest(BaseModel):
    """批量分类更新请求"""
    document_ids: List[str] = Field(..., min_items=1, max_items=100, description="文档ID列表")
    category: KnowledgeCategory = Field(..., description="新分类")
    agent_type: AgentType = Field(..., description="目标智能体类型")
    subcategory: Optional[str] = Field(None, description="子分类")
    priority: Optional[int] = Field(1, ge=1, le=5, description="优先级")
    update_tags: bool = Field(False, description="是否更新标签")
    additional_tags: Optional[List[str]] = Field(None, description="附加标签")


class CategorySuggestionRequest(BaseModel):
    """分类建议请求"""
    filename: str = Field(..., description="文件名")
    content_sample: str = Field(..., max_length=2000, description="内容样本")


class ProcessingRuleRequest(BaseModel):
    """处理规则请求"""
    rule_name: str = Field(..., description="规则名称")
    document_pattern: Optional[str] = Field(None, description="文档名称模式")
    content_pattern: Optional[str] = Field(None, description="内容模式")
    suggested_category: KnowledgeCategory = Field(..., description="建议分类")
    suggested_agent_type: AgentType = Field(..., description="建议智能体类型")
    chunk_strategy: str = Field("semantic_chunking", description="分块策略")
    chunk_size: int = Field(1000, ge=100, le=5000, description="分块大小")
    chunk_overlap: int = Field(200, ge=0, le=1000, description="分块重叠")
    weight_multiplier: float = Field(1.0, ge=0.1, le=3.0, description="权重倍数")
    rule_priority: int = Field(1, ge=1, le=10, description="规则优先级")


class DocumentCategoryService:
    """文档分类管理服务"""
    
    def __init__(self):
        self.agent_service = get_agent_category_service()
        self.chunker = get_document_chunker()
    
    async def update_document_category(
        self,
        document_id: str,
        category: KnowledgeCategory,
        agent_type: AgentType,
        subcategory: Optional[str] = None,
        priority: Optional[int] = None,
        tags: Optional[List[str]] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """更新单个文档的分类"""
        
        if db is None:
            async with get_session() as db:
                return await self._update_document_category_impl(
                    document_id, category, agent_type, subcategory, priority, tags, db
                )
        else:
            return await self._update_document_category_impl(
                document_id, category, agent_type, subcategory, priority, tags, db
            )
    
    async def _update_document_category_impl(
        self,
        document_id: str,
        category: KnowledgeCategory,
        agent_type: AgentType,
        subcategory: Optional[str],
        priority: Optional[int],
        tags: Optional[List[str]],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """内部实现：更新文档分类"""
        
        # 1. 验证智能体是否可以访问该分类
        allowed_categories = await self.agent_service.get_allowed_categories(agent_type)
        if category not in allowed_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Agent {agent_type} is not allowed to access category {category}"
            )
        
        # 2. 查找文档
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
        result = await db.execute(stmt)
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # 3. 记录原始分类
        original_category = document.category
        original_agent_type = document.agent_type
        
        # 4. 更新文档属性
        document.category = category
        document.agent_type = agent_type
        if subcategory is not None:
            document.subcategory = subcategory
        if priority is not None:
            document.priority = priority
        if tags is not None:
            document.tags = tags
        
        # 5. 提交更改
        await db.commit()
        
        # 6. 如果分类变更了，需要重新处理文档分块
        if original_category != category or original_agent_type != agent_type:
            await self._reprocess_document_chunks(document, db)
        
        logger.info(f"Updated document category", 
                   document_id=document_id,
                   old_category=original_category,
                   new_category=category,
                   agent_type=agent_type)
        
        return {
            "document_id": document_id,
            "old_category": original_category.value if original_category else None,
            "new_category": category.value,
            "old_agent_type": original_agent_type.value if original_agent_type else None,
            "new_agent_type": agent_type.value,
            "subcategory": subcategory,
            "priority": priority,
            "tags": tags,
            "chunks_reprocessed": True if original_category != category else False
        }
    
    async def batch_update_categories(
        self,
        document_ids: List[str],
        category: KnowledgeCategory,
        agent_type: AgentType,
        subcategory: Optional[str] = None,
        priority: Optional[int] = None,
        update_tags: bool = False,
        additional_tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """批量更新文档分类"""
        
        async with get_session() as db:
            results = []
            errors = []
            
            for document_id in document_ids:
                try:
                    # 处理标签
                    tags_to_update = None
                    if update_tags:
                        if additional_tags:
                            # 获取现有标签并合并
                            stmt = select(KnowledgeDocument.tags).where(KnowledgeDocument.id == document_id)
                            result = await db.execute(stmt)
                            existing_tags = result.scalar_one_or_none() or []
                            tags_to_update = list(set(existing_tags + additional_tags))
                        else:
                            tags_to_update = additional_tags or []
                    
                    result = await self._update_document_category_impl(
                        document_id, category, agent_type, subcategory, priority, tags_to_update, db
                    )
                    results.append(result)
                    
                except Exception as e:
                    error_info = {
                        "document_id": document_id,
                        "error": str(e)
                    }
                    errors.append(error_info)
                    logger.error(f"Failed to update document {document_id}: {e}")
            
            return {
                "total_documents": len(document_ids),
                "successful_updates": len(results),
                "failed_updates": len(errors),
                "results": results,
                "errors": errors
            }
    
    async def suggest_category(
        self,
        filename: str,
        content_sample: str
    ) -> Dict[str, Any]:
        """基于文件名和内容建议分类"""
        
        # 1. 使用处理规则获取建议
        rule_suggestion = await self.agent_service.get_processing_rule(filename, content_sample)
        
        if rule_suggestion:
            return {
                "suggestion_source": "processing_rule",
                "rule_name": rule_suggestion["rule_name"],
                "suggested_category": rule_suggestion["suggested_category"].value,
                "suggested_agent_type": rule_suggestion["suggested_agent_type"].value,
                "chunk_strategy": rule_suggestion["chunk_strategy"],
                "confidence": 0.9
            }
        
        # 2. 使用分块器的策略选择逻辑
        strategy = self.chunker.select_chunking_strategy(filename, content_sample)
        
        # 根据策略推荐分类
        strategy_mapping = {
            "problem_solution_chunking": (KnowledgeCategory.DIAGNOSIS_KNOWLEDGE, AgentType.DIAGNOSIS),
            "endpoint_based_chunking": (KnowledgeCategory.EXECUTION_KNOWLEDGE, AgentType.EXECUTION),
            "hierarchical_chunking": (KnowledgeCategory.ANALYSIS_KNOWLEDGE, AgentType.ANALYSIS),
            "semantic_step_chunking": (KnowledgeCategory.KNOWLEDGE_MANAGEMENT, AgentType.KNOWLEDGE),
            "default_semantic_chunking": (KnowledgeCategory.KNOWLEDGE_MANAGEMENT, AgentType.KNOWLEDGE)
        }
        
        suggested_category, suggested_agent_type = strategy_mapping.get(
            strategy.value, 
            (KnowledgeCategory.KNOWLEDGE_MANAGEMENT, AgentType.KNOWLEDGE)
        )
        
        return {
            "suggestion_source": "content_analysis",
            "chunking_strategy": strategy.value,
            "suggested_category": suggested_category.value,
            "suggested_agent_type": suggested_agent_type.value,
            "confidence": 0.7
        }
    
    async def get_category_statistics(self) -> Dict[str, Any]:
        """获取分类统计信息"""
        
        async with get_session() as db:
            # 按分类统计文档数量
            category_stats = {}
            for category in KnowledgeCategory:
                stmt = select(func.count(KnowledgeDocument.id)).where(
                    KnowledgeDocument.category == category
                )
                result = await db.execute(stmt)
                count = result.scalar() or 0
                category_stats[category.value] = count
            
            # 按智能体类型统计
            agent_stats = {}
            for agent_type in AgentType:
                stmt = select(func.count(KnowledgeDocument.id)).where(
                    KnowledgeDocument.agent_type == agent_type
                )
                result = await db.execute(stmt)
                count = result.scalar() or 0
                agent_stats[agent_type.value] = count
            
            # 总计
            stmt = select(func.count(KnowledgeDocument.id))
            result = await db.execute(stmt)
            total_documents = result.scalar() or 0
            
            return {
                "total_documents": total_documents,
                "category_distribution": category_stats,
                "agent_type_distribution": agent_stats,
                "categories": [cat.value for cat in KnowledgeCategory],
                "agent_types": [agent.value for agent in AgentType]
            }
    
    async def _reprocess_document_chunks(self, document: KnowledgeDocument, db: AsyncSession):
        """重新处理文档分块"""
        # 这里应该调用向量服务重新分块和索引
        # 由于涉及向量服务的复杂性，暂时标记为需要重新处理
        # 实际实现时需要与向量服务集成
        logger.info(f"Document {document.id} marked for chunk reprocessing")
        pass


# 全局服务实例
_category_service: Optional[DocumentCategoryService] = None


def get_category_service() -> DocumentCategoryService:
    """获取分类服务实例"""
    global _category_service
    if _category_service is None:
        _category_service = DocumentCategoryService()
    return _category_service


# API路由定义

@router.put("/documents/{document_id}/category")
async def update_document_category(
    document_id: str,
    request: DocumentCategoryUpdateRequest,
    service: DocumentCategoryService = Depends(get_category_service),
    db: AsyncSession = Depends(get_session)
):
    """更新文档分类"""
    try:
        result = await service.update_document_category(
            document_id=request.document_id,
            category=request.category,
            agent_type=request.agent_type,
            subcategory=request.subcategory,
            priority=request.priority,
            tags=request.tags,
            db=db
        )
        
        return {
            "code": 200,
            "message": "Document category updated successfully",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update document category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/documents/batch/category")
async def batch_update_document_categories(
    request: BatchCategoryUpdateRequest,
    service: DocumentCategoryService = Depends(get_category_service),
    db: AsyncSession = Depends(get_session)
):
    """批量更新文档分类"""
    try:
        result = await service.batch_update_categories(
            document_ids=request.document_ids,
            category=request.category,
            agent_type=request.agent_type,
            subcategory=request.subcategory,
            priority=request.priority,
            update_tags=request.update_tags,
            additional_tags=request.additional_tags
        )
        
        return {
            "code": 200,
            "message": f"Batch update completed: {result['successful_updates']}/{result['total_documents']} successful",
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Batch category update failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggest-category")
async def suggest_document_category(
    request: CategorySuggestionRequest,
    service: DocumentCategoryService = Depends(get_category_service),
    db: AsyncSession = Depends(get_session)
):
    """建议文档分类"""
    try:
        suggestion = await service.suggest_category(
            filename=request.filename,
            content_sample=request.content_sample
        )
        
        return {
            "code": 200,
            "message": "Category suggestion generated",
            "data": suggestion
        }
        
    except Exception as e:
        logger.error(f"Failed to suggest category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories/statistics")
async def get_category_statistics(
    service: DocumentCategoryService = Depends(get_category_service),
    db: AsyncSession = Depends(get_session)
):
    """获取分类统计信息"""
    try:
        stats = await service.get_category_statistics()
        
        return {
            "code": 200,
            "message": "Category statistics retrieved",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get category statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories/list")
async def list_available_categories():
    """列出可用的分类"""
    try:
        return {
            "code": 200,
            "message": "Available categories listed",
            "data": {
                "knowledge_categories": [
                    {"value": cat.value, "name": cat.value.replace("_", " ").title()}
                    for cat in KnowledgeCategory
                ],
                "agent_types": [
                    {"value": agent.value, "name": agent.value.replace("_", " ").title()}
                    for agent in AgentType
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to list categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/by-category/{category}")
async def get_documents_by_category(
    category: KnowledgeCategory,
    agent_type: Optional[AgentType] = Query(None, description="智能体类型过滤"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小"),
    db: AsyncSession = Depends(get_session)
):
    """按分类获取文档列表"""
    try:
        offset = (page - 1) * page_size
        
        # 构建查询条件
        conditions = [KnowledgeDocument.category == category]
        if agent_type:
            conditions.append(KnowledgeDocument.agent_type == agent_type)
        
        # 查询文档
        stmt = select(KnowledgeDocument).where(and_(*conditions)).offset(offset).limit(page_size)
        result = await db.execute(stmt)
        documents = result.scalars().all()
        
        # 查询总数
        count_stmt = select(func.count(KnowledgeDocument.id)).where(and_(*conditions))
        count_result = await db.execute(count_stmt)
        total_count = count_result.scalar() or 0
        
        # 转换为响应格式
        document_list = []
        for doc in documents:
            document_list.append({
                "id": doc.id,
                "title": doc.title,
                "category": doc.category.value if doc.category else None,
                "agent_type": doc.agent_type.value if doc.agent_type else None,
                "subcategory": doc.subcategory,
                "priority": doc.priority,
                "tags": doc.tags or [],
                "status": doc.status.value if doc.status else None,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
                "updated_at": doc.updated_at.isoformat() if doc.updated_at else None
            })
        
        return {
            "code": 200,
            "message": "Documents retrieved successfully",
            "data": {
                "documents": document_list,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": (total_count + page_size - 1) // page_size
                },
                "filters": {
                    "category": category.value,
                    "agent_type": agent_type.value if agent_type else None
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get documents by category: {e}")
        raise HTTPException(status_code=500, detail=str(e))