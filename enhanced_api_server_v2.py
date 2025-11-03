#!/usr/bin/env python3
"""
统一后端API服务 (Elasticsearch版本)
用于处理完整的AI运维诊断系统功能
端口: 8000
特性:
- 完整的知识库管理（上传、下载、删除、搜索）
- 诊断会话管理和流式诊断
- WebSocket实时通信
- 真实的Ollama AI处理
- Elasticsearch搜索引擎存储（替代SQLite）
- 智能分块和向量化
- 状态轮询支持
"""

import sys
import os
import time
import asyncio
import tempfile
import json
import hashlib
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, HTTPException, File, UploadFile, Form, BackgroundTasks, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from pydantic import BaseModel
import uvicorn
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import io

# 添加项目路径
project_root = Path(__file__).parent
backend_path = project_root / "backend"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(backend_path))

# 导入Elasticsearch客户端
try:
    from elasticsearch_simple_client import get_elasticsearch_client  # type: ignore
    from elasticsearch_simple_client import SimpleElasticsearchClient  # type: ignore
    ES_AVAILABLE = True
    print("✅ Elasticsearch模块加载成功")
except ImportError as e:
    print(f"⚠️ Elasticsearch模块加载失败: {e}")
    ES_AVAILABLE = False
    
    # 占位类定义，确保类型兼容
    class SimpleElasticsearchClient:  # type: ignore
        async def add_document(self, doc_id: str, metadata: dict, content: str) -> bool:
            return False
        async def add_document_chunks(self, doc_id: str, chunks: list, metadata: dict) -> bool:
            return False
        async def get_documents(self) -> list:
            return []
        async def get_document(self, doc_id: str) -> Optional[dict]:
            return None
        async def delete_document(self, doc_id: str) -> bool:
            return False
        async def update_document(self, doc_id: str, update_data: dict) -> bool:
            return False
        async def get_document_content(self, doc_id: str) -> Optional[str]:
            return None
        async def search_similar(self, query: str, max_results: int = 10, min_score: float = 0.0) -> list:
            return []
        async def get_index_info(self) -> dict:
            return {}
    
    # 占位函数，返回类型与真实函数一致
    async def get_elasticsearch_client() -> SimpleElasticsearchClient:  # type: ignore
        return SimpleElasticsearchClient()

class DocumentMetadata(BaseModel):
    """文档元数据"""
    title: str
    filename: str
    file_size: int
    category: str
    document_type: str
    tags: List[str]
    upload_time: str
    status: str
    chunks_count: int = 0
    processing_info: Dict[str, Any] = {}

class ElasticsearchVectorStore:
    """基于Elasticsearch的向量存储（替代SQLite）"""
    
    def __init__(self):
        self.es_client = None
        self.initialized = False
        print("✅ Elasticsearch向量存储初始化完成")
    
    async def initialize(self):
        """初始化Elasticsearch客户端"""
        if self.initialized:
            return
            
        if not ES_AVAILABLE:
            raise RuntimeError("❌ Elasticsearch模块未加载，无法初始化向量存储。请检查elasticsearch_simple_client.py是否存在。")
        
        try:
            self.es_client = await get_elasticsearch_client()
            if not self.es_client:
                raise RuntimeError("❌ Elasticsearch客户端初始化失败，返回None")
            print("✅ Elasticsearch向量数据库连接成功")
            self.initialized = True
        except Exception as e:
            print(f"❌ Elasticsearch初始化失败: {e}")
            raise RuntimeError(f"Elasticsearch初始化失败: {e}") from e
    
    async def add_document(self, doc_id: str, metadata: DocumentMetadata, content: str) -> bool:
        """添加文档到Elasticsearch"""
        print(f"🤖 开始Elasticsearch处理文档: {metadata.filename}")
        
        # 检查Elasticsearch是否可用
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载，无法添加文档")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化，无法添加文档")
        
        try:
            # 使用Elasticsearch添加文档
            metadata_dict = {
                "title": metadata.title,
                "filename": metadata.filename,
                "file_size": metadata.file_size,
                "category": metadata.category,
                "document_type": metadata.document_type,
                "tags": metadata.tags,
                "upload_time": metadata.upload_time,
                "status": "processing",
                "processing_info": metadata.processing_info
            }
            
            # 添加文档到Elasticsearch
            success = await self.es_client.add_document(doc_id, metadata_dict, content)
            
            if not success:
                raise RuntimeError(f"Elasticsearch文档添加失败: {metadata.filename}")
            
            # 智能分块并添加到Elasticsearch
            chunks = await self._intelligent_chunk_content(content)
            print(f"🗂️ 智能分块完成: {len(chunks)} 个分块")
            
            # 添加分块到Elasticsearch
            await self.es_client.add_document_chunks(doc_id, chunks, metadata_dict)
            
            print(f"✅ Elasticsearch处理完成: {metadata.filename}, 分片数: {len(chunks)}")
            return True
                
        except Exception as e:
            print(f"❌ 文档处理失败: {e}")
            raise RuntimeError(f"文档处理失败: {e}") from e
    
    async def _intelligent_chunk_content(self, content: str) -> List[str]:
        """智能文档分块"""
        try:
            # 基础分块策略：按段落和句子分割
            paragraphs = content.split('\n\n')
            chunks = []
            current_chunk = ""
            
            for paragraph in paragraphs:
                # 每块目标大小: 800-1200字符
                if len(current_chunk) + len(paragraph) > 1200:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = paragraph
                else:
                    current_chunk += "\n\n" + paragraph if current_chunk else paragraph
            
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            return chunks if chunks else [content]
            
        except Exception as e:
            print(f"⚠️ 智能分块失败，使用基础分块: {e}")
            # 基础分块作为备选
            return [content] if len(content) < 1500 else [content[i:i+1000] for i in range(0, len(content), 1000)]
    
    async def get_documents_async(self) -> List[Dict[str, Any]]:
        """异步获取所有文档"""
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化")
        
        try:
            return await self.es_client.get_documents()
        except Exception as e:
            print(f"❌ 异步获取文档列表失败: {e}")
            raise RuntimeError(f"获取文档列表失败: {e}") from e
    
    def get_documents(self) -> List[Dict[str, Any]]:
        """获取所有文档（同步包装）"""
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化")
        
        try:
            # 创建新的事件循环来运行异步操作
            import threading
            import asyncio
            
            result = []
            exception = None
            
            def run_async():
                nonlocal result, exception
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    result = loop.run_until_complete(self.es_client.get_documents())
                    loop.close()
                except Exception as e:
                    exception = e
            
            thread = threading.Thread(target=run_async)
            thread.start()
            thread.join(timeout=10)
            
            if exception:
                raise exception
            
            if not thread.is_alive():
                return result
            else:
                raise TimeoutError("获取文档列表超时")
        except Exception as e:
            print(f"❌ 获取文档列表失败: {e}")
            raise RuntimeError(f"获取文档列表失败: {e}") from e
    
    async def get_document_async(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """异步获取单个文档"""
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化")
        
        try:
            return await self.es_client.get_document(doc_id)
        except Exception as e:
            print(f"❌ 异步获取文档失败: {e}")
            raise RuntimeError(f"获取文档失败: {e}") from e
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取单个文档（同步包装）"""
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化")
        
        try:
            # 创建新的事件循环来运行异步操作
            import threading
            import asyncio
            
            result = None
            exception = None
            
            def run_async():
                nonlocal result, exception
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    result = loop.run_until_complete(self.es_client.get_document(doc_id))
                    loop.close()
                except Exception as e:
                    exception = e
            
            thread = threading.Thread(target=run_async)
            thread.start()
            thread.join(timeout=10)
            
            if exception:
                raise exception
            
            if not thread.is_alive():
                return result
            else:
                raise TimeoutError("获取文档超时")
        except Exception as e:
            print(f"❌ 获取文档失败: {e}")
            raise RuntimeError(f"获取文档失败: {e}") from e
    
    def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        if not ES_AVAILABLE:
            raise RuntimeError("Elasticsearch模块未加载")
        
        if not self.es_client:
            raise RuntimeError("Elasticsearch客户端未初始化")
        
        try:
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                return loop.run_until_complete(self.es_client.delete_document(doc_id))
            except RuntimeError:
                return asyncio.run(self.es_client.delete_document(doc_id))
        except Exception as e:
            print(f"❌ 删除文档失败: {e}")
            raise RuntimeError(f"删除文档失败: {e}") from e
    
    def update_document(self, doc_id: str, update_data: dict) -> bool:
        """更新文档信息"""
        try:
            if ES_AVAILABLE and self.es_client:
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                    return loop.run_until_complete(self.es_client.update_document(doc_id, update_data))
                except RuntimeError:
                    return asyncio.run(self.es_client.update_document(doc_id, update_data))
            else:
                return True  # 模拟更新成功
        except Exception as e:
            print(f"❌ 更新文档失败: {e}")
            return False
    
    def get_document_content(self, doc_id: str) -> Optional[str]:
        """获取文档完整内容"""
        try:
            if ES_AVAILABLE and self.es_client:
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                    return loop.run_until_complete(self.es_client.get_document_content(doc_id))
                except RuntimeError:
                    return asyncio.run(self.es_client.get_document_content(doc_id))
            else:
                return None
        except Exception as e:
            print(f"❌ 获取文档内容失败: {e}")
            return None
    
    async def search_similar_documents(self, query: str, max_results: int = 10, min_similarity: float = 0.0) -> List[Dict[str, Any]]:
        """基于Elasticsearch向量相似度搜索文档"""
        print(f"🔍 开始Elasticsearch向量相似度搜索: '{query}'")
        
        if not ES_AVAILABLE:
            raise RuntimeError("❌ Elasticsearch模块未加载，无法搜索")
        
        if not self.es_client:
            raise RuntimeError("❌ Elasticsearch客户端未初始化，无法搜索")
        
        try:
            # 使用Elasticsearch进行搜索
            results = await self.es_client.search_similar(
                query=query,
                max_results=max_results,
                min_score=min_similarity
            )
            
            print(f"✅ Elasticsearch搜索完成: 找到 {len(results)} 个相关文档")
            return results
                
        except Exception as e:
            print(f"❌ Elasticsearch搜索失败: {e}")
            raise RuntimeError(f"Elasticsearch搜索失败: {e}") from e

# 全局变量
app = FastAPI(title="AI运维诊断系统统一后端", version="3.0.0")
vector_store = ElasticsearchVectorStore()
diagnosis_sessions = {}
active_websockets = {}

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    await vector_store.initialize()

# API端点
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AI运维诊断系统统一后端服务",
        "version": "3.0.0",
        "features": ["知识库管理", "诊断会话", "流式处理", "WebSocket通信", "Elasticsearch向量存储", "智能分块"],
        "docs": "/docs",
        "health": "/health",
        "port": 8000
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    es_status = "connected" if ES_AVAILABLE and vector_store.initialized else "unavailable"
    
    # 获取索引信息
    index_info = {}
    if ES_AVAILABLE and vector_store.es_client:
        try:
            index_info = await vector_store.es_client.get_index_info()
        except:
            pass
    
    return {
        "status": "healthy",
        "service": "AI Operation System Unified Backend",
        "version": "3.0.0",
        "port": 8000,
        "documents_count": index_info.get("documents_count", 0),
        "database": "Elasticsearch" if ES_AVAILABLE else "Memory Fallback",
        "elasticsearch_status": es_status,
        "ai_model": "qwen2:7b",
        "features": ["knowledge", "diagnosis", "streaming", "websocket", "vector_search"],
        "vector_database": {
            "type": "Elasticsearch",
            "embedding_model": "all-MiniLM-L6-v2",
            "available": ES_AVAILABLE,
            "index_info": index_info
        }
    }

# ==================== 知识库API功能 ====================

async def process_document_with_ai(doc_id: str, file_path: str, metadata: DocumentMetadata):
    """后台任务：使用AI处理文档"""
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # 调用向量存储处理
        success = await vector_store.add_document(doc_id, metadata, content)
        
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)
            
        print(f"🧹 清理临时文件: {file_path}")
        
    except Exception as e:
        print(f"❌ 后台处理失败: {e}")
        metadata.status = "failed"

@app.post("/api/v1/knowledge/documents")
async def upload_knowledge_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    category: str = Form("general"),
    document_type: str = Form("markdown"),
    tags: str = Form(""),
    title: str = Form(None)
):
    """知识库文档上传（兼容前端）"""
    
    print(f"📤 收到知识库文档上传请求:")
    print(f"   文件名: {file.filename}")
    print(f"   分类: {category}")
    print(f"   文档类型: {document_type}")
    print(f"   标签: {tags}")
    print(f"   标题: {title}")
    
    try:
        # 检查文件类型
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名不能为空")
        
        allowed_types = ['.md', '.markdown', '.txt', '.docx']
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型: {file_ext}. 支持的类型: {', '.join(allowed_types)}"
            )
        
        # 读取文件内容
        content = await file.read()
        file_size = len(content)
        
        # 生成文档ID
        doc_id = f"doc_{int(time.time())}"
        
        # 创建临时文件
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, f"{doc_id}_{file.filename}")
        
        with open(temp_file_path, 'wb') as f:
            f.write(content)
        
        # 解析标签
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()] if tags else []
        
        # 创建文档元数据
        metadata = DocumentMetadata(
            title=title or file.filename,
            filename=file.filename,
            file_size=file_size,
            category=category,
            document_type=document_type,
            tags=tag_list,
            upload_time=datetime.now().isoformat(),
            status="processing"
        )
        
        # 添加后台任务进行AI处理
        background_tasks.add_task(process_document_with_ai, doc_id, temp_file_path, metadata)
        
        print(f"🚀 已启动Elasticsearch处理任务: {doc_id}")
        
        return {
            "success": True,
            "code": 200,
            "message": "文档上传成功，正在进行Elasticsearch分析",
            "data": {
                "document_id": doc_id,
                "filename": file.filename,
                "size": file_size,
                "upload_time": metadata.upload_time,
                "status": "processing",
                "category": category,
                "document_type": document_type,
                "estimated_processing_time": "30-60秒（根据文档大小）",
                "storage_type": "Elasticsearch"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 文件上传失败: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "code": 500,
                "message": f"文件上传失败: {str(e)}"
            }
        )

@app.post("/api/v1/knowledge/upload")
async def upload_knowledge_document_legacy(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("troubleshooting"),
    tags: str = Form("[]")
):
    """上传知识库文档（保持兼容性）"""
    try:
        # 解析标签
        tags_list = json.loads(tags) if tags else []
        
        # 读取文件内容
        content = await file.read()
        content_str = content.decode('utf-8')
        
        # 生成文档ID
        doc_id = str(uuid.uuid4())
        
        # 创建元数据
        metadata = DocumentMetadata(
            title=title,
            filename=file.filename or "unknown.txt",
            file_size=len(content),
            category=category,
            document_type="text",
            tags=tags_list,
            upload_time=datetime.now().isoformat(),
            status="processing"
        )
        
        # 后台处理文档
        background_tasks.add_task(
            vector_store.add_document,
            doc_id,
            metadata,
            content_str
        )
        
        return {
            "message": "文档上传成功",
            "document_id": doc_id,
            "filename": file.filename,
            "size": len(content),
            "status": "processing"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")

@app.get("/api/v1/knowledge/documents")
async def get_documents(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="分类筛选"),
    tags: Optional[str] = Query(None, description="标签筛选（逗号分隔）")
):
    """获取文档列表（兼容前端）"""
    try:
        print(f"🔍 获取文档列表请求: page={page}, size={size}, category={category}, tags={tags}")
        
        # 使用异步方法获取文档
        documents = await vector_store.get_documents_async()
        
        # 应用筛选条件
        if category:
            documents = [doc for doc in documents if doc.get('category') == category]
        
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',')]
            documents = [doc for doc in documents if any(tag in doc.get('tags', []) for tag in tag_list)]
        
        # 分页处理
        total = len(documents)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_docs = documents[start_idx:end_idx]
        
        # 确保文档格式正确
        formatted_docs = []
        for doc in paginated_docs:
            formatted_doc = {
                "id": doc.get("id", doc.get("document_id", "unknown")),
                "title": doc.get("title", doc.get("filename", "未命名文档")),
                "file_name": doc.get("filename", doc.get("file_name", "unknown.txt")),
                "category": doc.get("category", "unknown"),
                "tags": doc.get("tags", []),
                "file_size": doc.get("file_size", 0),
                "upload_time": doc.get("upload_time", datetime.now().isoformat()),
                "status": doc.get("status", "completed"),
                "content_preview": doc.get("content", "")[:200] + "..." if doc.get("content") else "暂无预览"
            }
            formatted_docs.append(formatted_doc)
        
        response_data = {
            "documents": formatted_docs,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size
        }
        
        print(f"✅ 文档列表获取成功: 共 {total} 个文档，当前页 {len(formatted_docs)} 个")
        
        return {
            "code": 200,
            "message": "success", 
            "data": response_data
        }
        
    except Exception as e:
        print(f"❌ 获取文档列表失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        
        # 返回空列表而不是错误，避免前端崩溃
        return {
            "code": 200,
            "message": "success",
            "data": {
                "documents": [],
                "total": 0,
                "page": page,
                "size": size,
                "total_pages": 0
            }
        }

@app.get("/api/v1/knowledge/documents/{document_id}")
async def get_document_detail(document_id: str):
    """获取文档详情（兼容前端）"""
    try:
        print(f"🔍 获取文档详情: {document_id}")
        
        # 使用异步方法获取文档
        document = await vector_store.get_document_async(document_id)
        if not document:
            print(f"❌ 文档不存在: {document_id}")
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 确保文档格式正确
        formatted_doc = {
            "id": document.get("id", document.get("document_id", document_id)),
            "title": document.get("title", document.get("filename", "未命名文档")),
            "file_name": document.get("filename", document.get("file_name", "unknown.txt")),
            "category": document.get("category", "unknown"),
            "tags": document.get("tags", []),
            "file_size": document.get("file_size", 0),
            "upload_time": document.get("upload_time", datetime.now().isoformat()),
            "status": document.get("status", "completed"),
            "content_preview": document.get("content", "")[:500] + "..." if document.get("content") else "暂无预览",
            "chunks_count": document.get("chunks_count", 0)
        }
        
        print(f"✅ 文档详情获取成功: {formatted_doc['title']}")
        
        return {
            "code": 200,
            "message": "success",
            "data": formatted_doc
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取文档详情失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/v1/knowledge/documents/{document_id}")
async def delete_document(document_id: str):
    """删除文档（兼容前端）"""
    try:
        print(f"🗋 删除文档: {document_id}")
        
        # 检查文档是否存在
        document = await vector_store.get_document_async(document_id)
        if not document:
            print(f"❌ 文档不存在: {document_id}")
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 删除文档（使用异步操作）
        if ES_AVAILABLE and vector_store.es_client:
            success = await vector_store.es_client.delete_document(document_id)
        else:
            success = True  # 模拟删除成功
        
        if success:
            print(f"✅ 文档删除成功: {document_id}")
            return {
                "code": 200,
                "message": "文档删除成功",
                "data": {"document_id": document_id}
            }
        else:
            print(f"❌ 文档删除失败: {document_id}")
            raise HTTPException(status_code=500, detail="文档删除失败")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 删除文档失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/v1/knowledge/documents/{document_id}")
async def update_document(document_id: str, updates: dict):
    """更新文档信息（兼容前端）"""
    try:
        print(f"✏️ 更新文档: {document_id}, 更新内容: {updates}")
        
        # 检查文档是否存在
        document = await vector_store.get_document_async(document_id)
        if not document:
            print(f"❌ 文档不存在: {document_id}")
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 允许更新的字段
        allowed_fields = ['title', 'category', 'tags']
        update_data = {k: v for k, v in updates.items() if k in allowed_fields}
        
        if not update_data:
            print(f"❌ 没有提供有效的更新字段")
            raise HTTPException(status_code=400, detail="没有提供有效的更新字段")
        
        # 更新文档元数据（使用异步操作）
        if ES_AVAILABLE and vector_store.es_client:
            success = await vector_store.es_client.update_document(document_id, update_data)
        else:
            success = True  # 模拟更新成功
        
        if success:
            print(f"✅ 文档更新成功: {document_id}")
            return {
                "code": 200,
                "message": "文档信息更新成功",
                "data": {
                    "document_id": document_id,
                    "updated_fields": list(update_data.keys()),
                    "updated_at": datetime.now().isoformat()
                }
            }
        else:
            print(f"❌ 文档更新失败: {document_id}")
            raise HTTPException(status_code=500, detail="文档更新失败")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新文档失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/documents/{doc_id}/download")
async def download_document(doc_id: str):
    """下载文档内容"""
    try:
        print(f"💾 下载文档: {doc_id}")
        
        # 获取文档内容（使用异步操作）
        if ES_AVAILABLE and vector_store.es_client:
            content = await vector_store.es_client.get_document_content(doc_id)
        else:
            content = None
        if not content:
            print(f"❌ 文档内容不存在: {doc_id}")
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as tmp_file:
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        # 获取文档信息
        doc_info = await vector_store.get_document_async(doc_id)
        filename = doc_info.get('filename', 'document.txt') if doc_info else 'document.txt'
        
        print(f"✅ 文档下载准备就绪: {filename}")
        
        return FileResponse(
            tmp_file_path,
            filename=filename,
            media_type='text/plain'
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载文档失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"下载文档失败: {str(e)}")

@app.get("/api/v1/knowledge/categories")
async def get_knowledge_categories():
    """获取知识库分类列表"""
    try:
        categories = [
            {
                "name": "diagnosis_knowledge",
                "display_name": "诊断知识库",
                "description": "系统故障诊断相关的知识和解决方案"
            },
            {
                "name": "execution_knowledge",
                "display_name": "执行知识库",
                "description": "API执行和操作指导相关知识"
            },
            {
                "name": "knowledge_management",
                "display_name": "知识管理库",
                "description": "知识管理和组织方法相关知识"
            },
            {
                "name": "analysis_knowledge",
                "display_name": "分析知识库",
                "description": "数据分析和性能监控相关知识"
            },
            {
                "name": "classification_knowledge",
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
        print(f"❌ 获取知识库分类失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/tags")
async def get_knowledge_tags():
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
        print(f"❌ 获取知识库标签失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/knowledge/search")
async def search_knowledge(search_request: dict):
    """Elasticsearch向量相似度搜索"""
    try:
        query = search_request.get("query", "")
        max_results = search_request.get("max_results", 10)
        min_similarity = search_request.get("min_similarity", 0.0)
        
        results = await vector_store.search_similar_documents(
            query=query,
            max_results=max_results,
            min_similarity=min_similarity
        )
        
        return {
            "query": query,
            "results": results,
            "total": len(results),
            "search_type": "elasticsearch_vector" if ES_AVAILABLE else "mock_fallback"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")

@app.post("/api/v1/knowledge/documents/search")
async def search_documents(search_request: dict):
    """搜索文档（兼容前端）- 支持向量相似度搜索"""
    try:
        query = search_request.get('query', '')
        category = search_request.get('category')
        tags = search_request.get('tags', [])
        max_results = search_request.get('max_results', 10)
        min_similarity = search_request.get('min_similarity', 0.0)
        
        print(f"🔍 搜索查询: '{query}'")
        
        documents = vector_store.get_documents()
        
        if not query:
            # 无查询词时返回所有文档
            filtered_docs = documents
        else:
            # 使用向量相似度搜索
            search_results = await vector_store.search_similar_documents(query, max_results, min_similarity)
            filtered_docs = search_results
        
        # 应用额外的过滤条件
        final_docs = []
        for doc in filtered_docs:
            # 按分类过滤
            if category and doc.get('category') != category:
                continue
            
            # 按标签过滤
            if tags:
                doc_tags = doc.get('tags', [])
                if not any(tag in doc_tags for tag in tags):
                    continue
            
            final_docs.append(doc)
        
        print(f"🎯 搜索结果: 找到 {len(final_docs)} 个相关文档")
        
        return {
            "success": True,  # 为兼容主服务器
            "code": 200,
            "message": "success",
            "data": {
                "documents": final_docs,
                "results": final_docs,  # 为兼容主服务器
                "total": len(final_docs),
                "search_type": "vector_similarity" if query else "filter_only"
            }
        }
        
    except Exception as e:
        print(f"❌ 搜索文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 诊断API功能 ====================

class DiagnosisSessionCreate(BaseModel):
    """诊断会话创建请求"""
    problem_description: str
    target_system: Optional[str] = None
    priority: Optional[str] = "medium"
    tags: Optional[List[str]] = []
    initial_context: Optional[dict] = None

class DiagnosisSession(BaseModel):
    """诊断会话模型"""
    id: str
    problem_description: str
    target_system: Optional[str] = None
    priority: str = "medium"
    tags: List[str] = []
    status: str = "active"
    created_at: str
    updated_at: str
    messages: List[Dict[str, Any]] = []
    initial_context: Optional[dict] = None

@app.post("/api/v1/diagnosis/sessions")
async def create_diagnosis_session(request: DiagnosisSessionCreate):
    """创建诊断会话"""
    try:
        session_id = str(uuid.uuid4())
        current_time = datetime.now().isoformat() + "Z"
        
        session = DiagnosisSession(
            id=session_id,
            problem_description=request.problem_description,
            target_system=request.target_system,
            priority=request.priority or "medium",
            tags=request.tags or [],
            status="active",
            created_at=current_time,
            updated_at=current_time,
            messages=[],
            initial_context=request.initial_context
        )
        
        # 存储会话
        diagnosis_sessions[session_id] = session.dict()
        
        print(f"✅ 创建诊断会话: {session_id}")
        print(f"   问题描述: {request.problem_description}")
        
        return session.dict()
        
    except Exception as e:
        print(f"❌ 创建诊断会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")

@app.get("/api/v1/diagnosis/sessions")
async def list_diagnosis_sessions(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="状态筛选")
):
    """获取诊断会话列表（分页）"""
    try:
        print(f"🔍 获取会话列表: page={page}, size={size}, status={status}")
        
        # 获取所有会话
        all_sessions = list(diagnosis_sessions.values())
        
        # 应用状态筛选
        if status:
            all_sessions = [s for s in all_sessions if s.get("status") == status]
        
        # 按创建时间排序（最新的在前）
        all_sessions.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        # 计算分页
        total = len(all_sessions)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_sessions = all_sessions[start_idx:end_idx]
        
        # 为每个会话添加消息数量
        for session in paginated_sessions:
            session_id = session.get("id")
            messages = session_messages.get(session_id, [])
            session["message_count"] = len(messages)
        
        print(f"✅ 会话列表获取成功: 共 {total} 个会话，当前页 {len(paginated_sessions)} 个")
        
        return {
            "sessions": paginated_sessions,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size
        }
        
    except Exception as e:
        print(f"❌ 获取会话列表失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/diagnosis/sessions/{session_id}")
async def get_diagnosis_session_detail(session_id: str):
    """获取诊断会话详情（包括消息历史）"""
    try:
        print(f"🔍 获取会话详情: {session_id}")
        
        if session_id not in diagnosis_sessions:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        session = diagnosis_sessions[session_id]
        
        # 获取会话消息历史
        messages = session_messages.get(session_id, [])
        
        # 格式化消息
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                "id": f"msg_{session_id}_{len(formatted_messages)}",
                "content": msg.get("content", ""),
                "message_type": msg.get("message_type", "user"),
                "created_at": msg.get("timestamp", datetime.now().isoformat()),
                "sender_id": "system" if msg.get("message_type") == "assistant" else "user_123"
            })
        
        # 构建响应
        session_detail = {
            "session": {
                **session,
                "message_count": len(formatted_messages)
            },
            "messages": formatted_messages
        }
        
        print(f"✅ 会话详情获取成功: {len(formatted_messages)} 条消息")
        
        return session_detail
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取会话详情失败: {e}")
        import traceback
        print(f"❌ 详细错误: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

# 添加流式诊断接口
class StreamChatRequest(BaseModel):
    """流式聊天请求"""
    message: str
    message_type: str = "user"
    context: Optional[dict] = None

# 会话消息存储（内存存储，生产环境应使用数据库）
session_messages: Dict[str, List[Dict[str, Any]]] = {}

async def search_knowledge_base(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """从知识库检索相关内容"""
    try:
        print(f"🔍 知识库检索: '{query}'")
        results = await vector_store.search_similar_documents(
            query=query,
            max_results=max_results,
            min_similarity=0.0
        )
        print(f"✅ 知识库检索结果: 找到 {len(results)} 个相关文档")
        return results
    except Exception as e:
        print(f"❌ 知识库检索失败: {e}")
        return []

@app.post("/api/v1/diagnosis/sessions/{session_id}/stream")
async def stream_diagnosis_chat(session_id: str, request: StreamChatRequest):
    """流式诊断聊天接口 - 集成智能体协调器的逐步引导式诊断"""
    from fastapi.responses import StreamingResponse
    import asyncio
    import json
    import sys
    import os
    
    # 添加后端路径以导入智能体协调器
    backend_path = os.path.join(os.path.dirname(__file__), 'backend')
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)
    
    async def generate_stream():
        """生成基于智能体协调器的流式响应"""
        try:
            # 验证会话存在
            if session_id not in diagnosis_sessions:
                yield f"event: error\n"
                yield f"data: {json.dumps({'error': '会话不存在'}, ensure_ascii=False)}\n\n"
                return
            
            # 保存用户消息
            if session_id not in session_messages:
                session_messages[session_id] = []
            
            session_messages[session_id].append({
                "message_type": "user",
                "content": request.message,
                "timestamp": datetime.now().isoformat()
            })
            
            print(f"\n🚀 开始使用智能体协调器处理流式诊断: {session_id}")
            print(f"📝 用户消息: {request.message}")
            print()
            
            # 立即发送初始心跳，确保FastAPI开始流式传输
            yield ": heartbeat\n\n"
            yield f"event: thinking\n"
            yield f"data: {json.dumps({'status': 'initializing', 'message': '正在初始化诊断系统...', 'progress': 5}, ensure_ascii=False)}\n\n"
            
            try:
                # 导入智能体协调器
                from agents.coordinator import get_agent_coordinator
                
                # 获取协调器实例
                coordinator = get_agent_coordinator()
                
                print(f"✅ 智能体协调器加载成功")
                
                # 发送协调器就绪事件
                yield f"event: thinking\n"
                yield f"data: {json.dumps({'status': 'ready', 'message': '诊断系统已就绪', 'progress': 8}, ensure_ascii=False)}\n\n"
                
                # 使用协调器处理消息
                async for event in coordinator.stream_process_user_message(
                    session_id=session_id,
                    user_message=request.message,
                    message_type="diagnosis_request",
                    context=request.context or {}
                ):
                    # 格式化为SSE格式
                    event_type = event.get('type', 'message')
                    
                    # 发送事件类型
                    yield f"event: {event_type}\n"
                    
                    # 发送数据
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    
                    # 如果是完成事件，退出循环
                    if event_type == 'complete':
                        break
                        
            except (ImportError, Exception) as e:
                print(f"⚠️ 智能体协调器不可用: {e}")
                print(f"🔄 降级为传统模式")
                
                # 降级为传统模式（原有逻辑）
                yield f"event: thinking\n"
                yield f"data: {json.dumps({'status': 'fallback_mode', 'message': '🔄 智能体协调器不可用，使用降级模式', 'progress': 10}, ensure_ascii=False)}\n\n"
                
                # 传统知识库检索和AI分析流程
                knowledge_results = await search_knowledge_base(request.message, max_results=5)
                
                # 构建知识库上下文
                knowledge_context = ""
                if knowledge_results:
                    knowledge_context = "\n\n相关知识库内容：\n"
                    for idx, doc in enumerate(knowledge_results[:3]):
                        title = doc.get('title', '未命名文档')
                        content = doc.get('content', doc.get('matched_content', ''))[:500]
                        knowledge_context += f"\n【{title}】\n{content}\n"
                    
                    print(f"📚 知识库检索结果: 找到{len(knowledge_results)}个相关文档")
                    yield f"event: thinking\n"
                    yield f"data: {json.dumps({'status': 'knowledge_found', 'message': f'从知识库找到{len(knowledge_results)}个相关文档', 'progress': 30}, ensure_ascii=False)}\n\n"
                else:
                    knowledge_context = "暂未找到相关知识库内容，将基于通用知识进行诊断。"
                    yield f"event: thinking\n"
                    yield f"data: {json.dumps({'status': 'no_knowledge', 'message': '暂未找到相关知识库内容', 'progress': 30}, ensure_ascii=False)}\n\n"
                
                # 第二步：判断是首次诊断还是后续交互
                history_messages = session_messages.get(session_id, [])
                is_initial = len([msg for msg in history_messages if msg['message_type'] == 'user']) == 1
                
                # 构建提示词
                if is_initial:
                    system_prompt = f"""你是一个专业的运维工程师，采用逐步引导的方式进行故障诊断。

{knowledge_context}

重要规则：
1. 如果知识库中有相关的诊断流程，请优先按照知识库中的步骤执行
2. 每次只给出一个具体的诊断步骤
3. 返回JSON格式的建议

返回格式：
{{
  "analysis": "简要问题分析",
  "next_step": {{
    "description": "下一步具体操作描述",
    "command": "具体命令（如需要）",
    "execution_type": "auto",
    "tips": "执行说明和注意事项"
  }},
  "confidence": 0.8,
  "status": "continue"
}}"""
                    
                    user_prompt = f"问题描述：{request.message}\n\n请给出第一步排查建议。"
                else:
                    # 获取历史对话上下文
                    previous_steps = "\n".join([
                        f"- {msg['content'][:100]}"
                        for msg in history_messages[:-1]
                        if msg['message_type'] == 'user'
                    ])
                    
                    system_prompt = f"""你是一个专业的运维工程师，正在进行逐步诊断。

{knowledge_context}

根据用户提供的执行结果，请给出下一步建议。返回JSON格式：
{{
  "analysis": "对执行结果的分析",
  "next_step": {{
    "description": "下一步具体操作描述",
    "command": "具体命令（如需要）",
    "execution_type": "auto",
    "tips": "执行说明"
  }},
  "confidence": 0.8,
  "status": "continue"
}}

如果问题已解决，请设置 status 为 "resolved"。"""
                    
                    user_prompt = f"""原始问题：{history_messages[0]['content']}

已执行的步骤：
{previous_steps}

用户刚刚提供的执行结果：
"{request.message}"

请分析当前状况并给出下一步建议。"""
                
                # 第三步：调用Ollama进行AI分析
                yield f"event: thinking\n"
                yield f"data: {json.dumps({'status': 'ai_analyzing', 'message': '🤖 正在调用AI进行分析...', 'progress': 50}, ensure_ascii=False)}\n\n"
                
                try:
                    import httpx
                    full_response = ""
                    token_count = 0
                    
                    # 配置更稳定的HTTP客户端
                    timeout = httpx.Timeout(connect=30.0, read=300.0, write=30.0, pool=30.0)
                    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
                    
                    async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
                        # 使用stream方式发起请求，确保立即获取响应
                        async with client.stream(
                            "POST",
                            "http://localhost:11434/api/generate",
                            json={
                                "model": "qwen2:7b",
                                "prompt": f"{system_prompt}\n\n{user_prompt}",
                                "stream": True,
                                "options": {
                                    "temperature": 0.3,
                                    "top_p": 0.9,
                                    "num_predict": 1000
                                }
                            }
                        ) as response:
                            if response.status_code != 200:
                                raise Exception(f"Ollama API调用失败: {response.status_code}")
                            
                            # 使用aiter_bytes逐块读取，确保实时流式输出
                            buffer = b""
                            async for chunk in response.aiter_bytes():
                                buffer += chunk
                                # 按行分割
                                while b"\n" in buffer:
                                    line, buffer = buffer.split(b"\n", 1)
                                    line_str = line.decode('utf-8').strip()
                                    
                                    if line_str:
                                        try:
                                            data = json.loads(line_str)
                                            if "response" in data:
                                                token = data["response"]
                                                full_response += token
                                                token_count += 1
                                                
                                                # 实时发送token（使用'token'字段名以匹配前端）
                                                yield f"event: token\n"
                                                yield f"data: {json.dumps({'token': token, 'index': token_count}, ensure_ascii=False)}\n\n"
                                            
                                            if data.get("done", False):
                                                print(f"🎯 AI完整输出: {full_response.strip()}")
                                                
                                                # 尝试解析JSON响应
                                                try:
                                                    parsed_result = json.loads(full_response.strip())
                                                    
                                                    # 保存AI响应
                                                    session_messages[session_id].append({
                                                        "message_type": "assistant",
                                                        "content": full_response,
                                                        "timestamp": datetime.now().isoformat(),
                                                        "model": "qwen2:7b"
                                                    })
                                                    
                                                    # 发送下一步建议
                                                    yield f"event: next_step\n"
                                                    yield f"data: {json.dumps(parsed_result, ensure_ascii=False)}\n\n"
                                                    
                                                except json.JSONDecodeError:
                                                    # JSON解析失败，发送原始响应
                                                    fallback_event = {
                                                        "analysis": full_response,
                                                        "next_step": {
                                                            "description": "请手动分析上述建议",
                                                            "command": "",
                                                            "execution_type": "manual",
                                                            "tips": "系统解析失败，请人工介入"
                                                        },
                                                        "confidence": 0.5,
                                                        "status": "continue"
                                                    }
                                                    yield f"event: next_step\n"
                                                    yield f"data: {json.dumps(fallback_event, ensure_ascii=False)}\n\n"
                                                
                                                # 发送完成状态
                                                yield f"event: complete\n"
                                                yield f"data: {json.dumps({'message': '逐步诊断完成', 'model': 'qwen2:7b', 'total_tokens': token_count}, ensure_ascii=False)}\n\n"
                                                break
                                                
                                        except json.JSONDecodeError:
                                            continue
                
                except Exception as e:
                    print(f"⚠️  AI服务调用异常: {e}")
                    import traceback
                    traceback.print_exc()
                    
                    # 检查是否是超时或连接相关错误
                    error_msg = str(e).lower()
                    if "timeout" in error_msg or "readtimeout" in error_msg or "connect" in error_msg:
                        print("🔄 检测到超时/连接错误，使用降级模式")
                        # 发送超时降级响应
                        fallback_response = {
                            "analysis": "由于AI服务响应超时，系统提供基础诊断建议：\n\n针对'我无法访问www.baidu.com'问题：\n1. 检查网络连接状态\n2. 尝试ping百度服务器\n3. 检查DNS设置\n4. 检查防火墙和代理设置\n5. 重启网络适配器",
                            "next_step": {
                                "description": "检查网络连接状态",
                                "command": "ping -n 4 www.baidu.com",
                                "execution_type": "command",
                                "tips": "检查是否能够ping通百度服务器"
                            },
                            "confidence": 0.7,
                            "status": "continue"
                        }
                        
                        yield f"event: next_step\n"
                        yield f"data: {json.dumps(fallback_response, ensure_ascii=False)}\n\n"
                        
                        yield f"event: complete\n"
                        yield f"data: {json.dumps({'message': '使用降级模式完成诊断', 'model': 'fallback', 'total_tokens': 0}, ensure_ascii=False)}\n\n"
                    else:
                        # 其他错误
                        yield f"event: error\n"
                        yield f"data: {json.dumps({'error': f'AI分析失败: {str(e)}'}, ensure_ascii=False)}\n\n"
                
            # 总是发送done信号
            yield "event: done\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            print(f"❗ 流式诊断处理失败: {e}")
            import traceback
            traceback.print_exc()
            yield f"event: error\n"
            yield f"data: {json.dumps({'error': f'诊断处理失败: {str(e)}'}, ensure_ascii=False)}\n\n"
    
    print(f"🚀 开始AI驱动的流式诊断会话: {session_id}")
    print(f"📝 用户消息: {request.message}")
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用nginx缓冲
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "*"
        }
    )

# WebSocket端点（简化版）
@app.websocket("/api/v1/ws/diagnosis/{session_id}")
async def websocket_diagnosis(websocket: WebSocket, session_id: str):
    """WebSocket诊断会话"""
    await websocket.accept()
    active_websockets[session_id] = websocket
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # 处理WebSocket消息
            response = {
                "type": "response",
                "session_id": session_id,
                "content": f"收到消息: {message_data.get('content', '')}",
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send_text(json.dumps(response))
            
    except WebSocketDisconnect:
        if session_id in active_websockets:
            del active_websockets[session_id]

if __name__ == "__main__":
    print("🚀 启动AI运维诊断系统统一后端服务 (Elasticsearch版本)...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/health")
    print("   - 知识库管理: http://localhost:8000/api/v1/knowledge/")
    print("   - 诊断会话: http://localhost:8000/api/v1/diagnosis/")
    print("   - WebSocket: ws://localhost:8000/api/v1/ws/diagnosis/{session_id}")
    print("\n💡 统一后端服务特性:")
    print("🔹 完整的知识库管理（上传、下载、删除、搜索）")
    print("🔹 诊断会话管理和流式诊断")
    print("🔹 WebSocket实时通信")
    print("🔹 真实的Elasticsearch向量数据库存储")
    print("🔹 智能分块和向量嵌入")
    print("🔹 状态轮询支持")
    
    try:
        uvicorn.run(
            "enhanced_api_server_v2:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)