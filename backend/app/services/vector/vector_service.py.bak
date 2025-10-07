"""
"""
向量搜索服务
"""
import os
from typing import List, Dict, Any, Optional
from app.services.vector.chroma_client import get_chroma_client
from app.core.logging import get_logger

logger = get_logger(__name__)


class VectorSearchService:
    """向量搜索服务"""
    
    def __init__(self):
        self.chroma_client = None
    
    async def _get_client(self):
        """获取Chroma客户端"""
        if self.chroma_client is None:
            self.chroma_client = await get_chroma_client()
        return self.chroma_client
    
    async def add_knowledge_documents(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[str]:
        """添加知识库文档"""
        try:
            client = await self._get_client()
            
            texts = []
            metadatas = []
            ids = []
            
            for doc in documents:
                texts.append(doc['content'])
                metadatas.append({
                    'document_id': doc['document_id'],
                    'title': doc.get('title', ''),
                    'category': doc.get('category', ''),
                    'tags': doc.get('tags', []),
                    'chunk_index': doc.get('chunk_index', 0),
                    'created_at': doc.get('created_at', ''),
                })
                ids.append(doc['chunk_id'])
            
            result_ids = await client.add_documents(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info("Knowledge documents added", count=len(result_ids))
            return result_ids
            
        except Exception as e:
            logger.error("Failed to add knowledge documents", error=str(e))
            raise
    
    async def search_knowledge(
        self,
        query: str,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """搜索知识库"""
        try:
            client = await self._get_client()
            
            # 构建搜索条件
            where_conditions = {}
            if category:
                where_conditions['category'] = category
            
            # 执行向量搜索
            results = await client.search_similar(
                query=query,
                n_results=limit,
                where=where_conditions if where_conditions else None
            )
            
            # 格式化结果
            search_results = []
            for i, doc in enumerate(results['documents']):
                metadata = results['metadatas'][i]
                distance = results['distances'][i]
                
                # 如果指定了标签过滤
                if tags:
                    doc_tags = metadata.get('tags', [])
                    if not any(tag in doc_tags for tag in tags):
                        continue
                
                search_results.append({
                    'id': results['ids'][i],
                    'content': doc,
                    'metadata': metadata,
                    'relevance_score': 1 - distance,  # 转换为相似度分数
                    'document_id': metadata.get('document_id'),
                    'title': metadata.get('title', ''),
                    'category': metadata.get('category', ''),
                    'tags': metadata.get('tags', [])
                })
            
            logger.info("Knowledge search completed", query=query[:50], results=len(search_results))
            return search_results
            
        except Exception as e:
            logger.error("Failed to search knowledge", error=str(e))
            return []
    
    async def update_document_chunk(
        self,
        chunk_id: str,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """更新文档片段"""
        try:
            client = await self._get_client()
            return await client.update_document(
                document_id=chunk_id,
                document=content,
                metadata=metadata
            )
        except Exception as e:
            logger.error("Failed to update document chunk", error=str(e))
            return False
    
    async def delete_document_chunks(self, chunk_ids: List[str]) -> bool:
        """删除文档片段"""
        try:
            client = await self._get_client()
            return await client.delete_documents(chunk_ids)
        except Exception as e:
            logger.error("Failed to delete document chunks", error=str(e))
            return False
    
    async def get_related_documents(
        self,
        document_id: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取相关文档"""
        try:
            client = await self._get_client()
            
            # 根据文档ID搜索
            results = await client.search_by_metadata(
                where={'document_id': document_id},
                n_results=1
            )
            
            if not results['documents']:
                return []
            
            # 使用第一个文档的内容搜索相关文档
            first_doc = results['documents'][0]
            related_results = await client.search_similar(
                query=first_doc,
                n_results=limit + 1  # +1 因为会包含自己
            )
            
            # 过滤掉自己，格式化结果
            related_docs = []
            for i, doc in enumerate(related_results['documents']):
                metadata = related_results['metadatas'][i]
                if metadata.get('document_id') != document_id:
                    related_docs.append({
                        'id': related_results['ids'][i],
                        'content': doc[:200] + '...' if len(doc) > 200 else doc,
                        'metadata': metadata,
                        'relevance_score': 1 - related_results['distances'][i]
                    })
            
            return related_docs[:limit]
            
        except Exception as e:
            logger.error("Failed to get related documents", error=str(e))
            return []
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            client = await self._get_client()
            return await client.get_collection_info()
        except Exception as e:
            logger.error("Failed to get collection stats", error=str(e))
            return {}


# 全局向量搜索服务实例
_vector_search_service: Optional[VectorSearchService] = None


def get_vector_search_service() -> VectorSearchService:
    """获取向量搜索服务实例"""
    global _vector_search_service
    if _vector_search_service is None:
        _vector_search_service = VectorSearchService()
    return _vector_search_service


# 为了兼容API中的使用，添加别名
class VectorService(VectorSearchService):
    """向量服务 - VectorSearchService的别名"""
    
    async def list_documents(
        self,
        user_id: str = None,
        page: int = 1,
        page_size: int = 20,
        category: str = None
    ) -> List[Dict[str, Any]]:
        """获取文档列表"""
        try:
            client = await self._get_client()
            # 获取所有文档的元数据
            result = await client.search_by_metadata(where={}, n_results=1000)
            
            documents = []
            seen_docs = set()
            
            for i, metadata in enumerate(result.get("metadatas", [])):
                if not metadata:
                    continue
                
                doc_id = metadata.get("document_id")
                if not doc_id or doc_id in seen_docs:
                    continue
                
                # 用户过滤
                if user_id and metadata.get("user_id") != user_id:
                    continue
                
                # 类别过滤
                if category and metadata.get("category") != category:
                    continue
                
                documents.append({
                    "document_id": doc_id,
                    "filename": metadata.get("filename", ""),
                    "size": metadata.get("file_size", 0),
                    "upload_time": metadata.get("upload_time", ""),
                    "user_id": metadata.get("user_id", ""),
                    "username": metadata.get("username", ""),
                    "description": metadata.get("description", ""),
                    "category": metadata.get("category", ""),
                    "status": "active",
                    "chunk_count": 1
                })
                seen_docs.add(doc_id)
            
            # 排序和分页
            documents.sort(key=lambda x: x.get("upload_time", ""), reverse=True)
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            
            return documents[start_idx:end_idx]
            
        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            return []
    
    async def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """获取文档详情"""
        try:
            client = await self._get_client()
            result = await client.search_by_metadata(
                where={"document_id": document_id},
                n_results=100
            )
            
            if not result.get("metadatas"):
                return None
            
            metadata = result["metadatas"][0]
            content = result.get("documents", [""])[0] if result.get("documents") else ""
            
            return {
                "document_id": document_id,
                "filename": metadata.get("filename", ""),
                "content": content,
                "metadata": metadata,
                "chunk_count": len(result.get("metadatas", []))
            }
            
        except Exception as e:
            logger.error(f"Error getting document: {e}")
            return None
    
    async def delete_document(self, document_id: str) -> bool:
        """删除文档"""
        try:
            client = await self._get_client()
            
            # 获取所有相关的chunks
            result = await client.search_by_metadata(
                where={"document_id": document_id},
                n_results=1000
            )
            
            if not result.get("ids"):
                return False
            
            # 删除所有chunks
            success = await client.delete_documents(result["ids"])
            
            if success:
                logger.info(f"Deleted document {document_id} with {len(result['ids'])} chunks")
            
            return success
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            return False
    
    async def reindex_document(self, document_id: str, file_path: str) -> bool:
        """重新索引文档"""
        try:
            # 先删除原有索引
            await self.delete_document(document_id)
            
            # 重新添加文档
            filename = os.path.basename(file_path)
            if "_" in filename:
                filename = filename.split("_", 1)[-1]  # 去掉document_id前缀
            
            return await self.add_document(
                document_id=document_id,
                file_path=file_path,
                filename=filename
            )
            
        except Exception as e:
            logger.error(f"Error reindexing document: {e}")
            return False
    
    async def get_stats(self, user_id: str = None) -> Dict[str, Any]:
        """获取统计信息"""
        try:
            client = await self._get_client()
            result = await client.search_by_metadata(where={}, n_results=10000)
            
            total_chunks = len(result.get("metadatas", []))
            documents = set()
            categories = {}
            user_docs = 0
            
            for metadata in result.get("metadatas", []):
                if not metadata:
                    continue
                
                doc_id = metadata.get("document_id")
                if doc_id:
                    documents.add(doc_id)
                
                category = metadata.get("category", "unknown")
                categories[category] = categories.get(category, 0) + 1
                
                if user_id and metadata.get("user_id") == user_id:
                    user_docs += 1
            
            return {
                "total_documents": len(documents),
                "total_chunks": total_chunks,
                "user_documents": user_docs if user_id else None,
                "categories": categories,
                "collection_name": "knowledge_base"
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}


# 全局VectorService实例
_vector_service: Optional[VectorService] = None


def get_vector_service() -> VectorService:
    """获取向量服务实例"""
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorService()
    return _vector_service