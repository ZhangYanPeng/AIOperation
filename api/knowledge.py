from fastapi import APIRouter, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import List, Optional
import uuid
from datetime import datetime

router = APIRouter()


@router.post("/knowledge/documents")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...),
    tags: str = Form(None)
):
    """上传知识库文档"""
    
    # 检查文件类型
    allowed_types = ['.md', '.txt', '.docx', '.pdf', '.xlsx']
    file_ext = ''
    if file.filename and '.' in file.filename:
        file_ext = '.' + file.filename.split('.')[-1]
    
    if file_ext not in allowed_types:
        return JSONResponse(
            status_code=400,
            content={"error": f"不支持的文件类型。支持的类型: {', '.join(allowed_types)}"}
        )
    
    # 生成文档 ID
    document_id = f"doc_{uuid.uuid4().hex[:12]}"
    
    # 模拟文件处理
    file_content = await file.read()
    file_size = len(file_content)
    
    # 解析标签
    tag_list = [tag.strip() for tag in tags.split(',')] if tags else []
    
    return {
        "document_id": document_id,
        "filename": file.filename,
        "file_size": file_size,
        "category": category,
        "tags": tag_list,
        "status": "processing",
        "estimated_completion_time": datetime.now().isoformat(),
        "message": "文档上传成功，正在处理中..."
    }


@router.get("/knowledge/documents")
async def list_documents(
    category: Optional[str] = None,
    tags: Optional[str] = None,
    page: int = 1,
    size: int = 20,
    search: Optional[str] = None
):
    """查询知识库文档列表"""
    
    # 模拟文档列表
    documents = [
        {
            "document_id": "doc_123456",
            "title": "Linux性能调优指南",
            "filename": "linux_performance_guide.md",
            "category": "troubleshooting",
            "tags": ["linux", "performance", "optimization"],
            "file_size": 15720,
            "created_time": datetime.now().isoformat(),
            "status": "processed"
        },
        {
            "document_id": "doc_789012",
            "title": "MySQL数据库故障排查手册",
            "filename": "mysql_troubleshooting.pdf",
            "category": "database",
            "tags": ["mysql", "database", "troubleshooting"],
            "file_size": 2456789,
            "created_time": datetime.now().isoformat(),
            "status": "processed"
        }
    ]
    
    # 简单过滤逻辑
    filtered_docs = documents
    if category:
        filtered_docs = [doc for doc in filtered_docs if doc["category"] == category]
    
    if search:
        filtered_docs = [
            doc for doc in filtered_docs 
            if search.lower() in doc["title"].lower() or search.lower() in doc["filename"].lower()
        ]
    
    return {
        "documents": filtered_docs,
        "total_count": len(filtered_docs),
        "page": page,
        "size": size,
        "filters": {
            "category": category,
            "tags": tags,
            "search": search
        }
    }


@router.get("/knowledge/documents/{document_id}")
async def get_document_detail(document_id: str):
    """获取文档详情"""
    
    return {
        "document_id": document_id,
        "title": "Linux性能调优指南",
        "filename": "linux_performance_guide.md",
        "category": "troubleshooting",
        "tags": ["linux", "performance", "optimization"],
        "file_size": 15720,
        "content_preview": "# Linux性能调优指南\n\n## 1. CPU性能调优\n\n### 1.1 CPU使用率监控\n...",
        "created_time": datetime.now().isoformat(),
        "last_modified": datetime.now().isoformat(),
        "status": "processed",
        "processing_info": {
            "chunks_count": 25,
            "vector_embedding_status": "completed"
        }
    }


@router.post("/knowledge/search")
async def search_knowledge(query: dict):
    """搜索知识库"""
    
    search_query = query.get("query", "")
    category = query.get("category")
    top_k = query.get("top_k", 10)
    
    # 模拟搜索结果
    search_results = [
        {
            "document_id": "doc_123456",
            "title": "Linux性能调优指南",
            "content_snippet": f"...在处理{search_query}相关问题时，首先需要检查系统资源使用情况...",
            "category": "troubleshooting",
            "relevance_score": 0.85,
            "matched_chunks": [
                {
                    "chunk_id": "chunk_001",
                    "content": "CPU使用率过高通常由以下原因导致：1. 进程占用过多CPU资源...",
                    "score": 0.92
                }
            ]
        },
        {
            "document_id": "doc_789012",
            "title": "系统监控最佳实践",
            "content_snippet": f"监控{search_query}的关键指标包括...",
            "category": "monitoring",
            "relevance_score": 0.78,
            "matched_chunks": [
                {
                    "chunk_id": "chunk_045",
                    "content": "使用top、htop、iostat等工具进行系统监控...",
                    "score": 0.81
                }
            ]
        }
    ]
    
    return {
        "query": search_query,
        "total_results": len(search_results),
        "results": search_results,
        "search_time_ms": 156,
        "suggestions": [
            "CPU性能优化",
            "内存使用分析",
            "系统负载监控"
        ]
    }


@router.delete("/knowledge/documents/{document_id}")
async def delete_document(document_id: str):
    """删除文档"""
    
    return {
        "document_id": document_id,
        "status": "deleted",
        "message": "文档删除成功",
        "timestamp": datetime.now().isoformat()
    }


@router.get("/knowledge/categories")
async def get_categories():
    """获取知识库分类"""
    
    return {
        "categories": [
            {
                "name": "troubleshooting",
                "display_name": "故障排查",
                "document_count": 25,
                "description": "系统故障诊断和解决方案"
            },
            {
                "name": "monitoring",
                "display_name": "系统监控",
                "document_count": 18,
                "description": "系统监控工具和方法"
            },
            {
                "name": "database",
                "display_name": "数据库",
                "document_count": 12,
                "description": "数据库运维和优化"
            },
            {
                "name": "network",
                "display_name": "网络",
                "document_count": 8,
                "description": "网络配置和故障排查"
            }
        ]
    }


@router.get("/knowledge/stats")
async def get_knowledge_stats():
    """获取知识库统计信息"""
    
    return {
        "total_documents": 63,
        "total_chunks": 1247,
        "categories": {
            "troubleshooting": 25,
            "monitoring": 18,
            "database": 12,
            "network": 8
        },
        "file_types": {
            "markdown": 35,
            "pdf": 15,
            "docx": 8,
            "txt": 5
        },
        "total_size_mb": 125.6,
        "last_updated": datetime.now().isoformat()
    }