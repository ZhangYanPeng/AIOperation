"""
Chroma向量数据库客户端
"""
import uuid
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ChromaClient:
    """Chroma向量数据库客户端"""
    
    def __init__(self):
        self.client = None
        self.collection = None
        self.embedding_model = None
        self._initialize_client()
    
    def _initialize_client(self):
        """初始化Chroma客户端"""
        try:
            # 创建Chroma客户端
            self.client = chromadb.HttpClient(
                host=settings.chroma.host,
                port=settings.chroma.port,
                settings=Settings(
                    chroma_client_auth_provider="chromadb.auth.token.TokenAuthClientProvider",
                    chroma_client_auth_credentials_provider="chromadb.auth.token.TokenAuthCredentialsProvider"
                )
            )
            
            # 获取或创建集合
            try:
                self.collection = self.client.get_collection(
                    name=settings.chroma.collection_name
                )
                logger.info("Connected to existing Chroma collection")
            except Exception:
                self.collection = self.client.create_collection(
                    name=settings.chroma.collection_name,
                    metadata={"description": "AI Operation knowledge base"}
                )
                logger.info("Created new Chroma collection")
            
            # 初始化嵌入模型
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Chroma client initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize Chroma client", error=str(e))
            raise
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """生成文本嵌入向量"""
        try:
            embeddings = self.embedding_model.encode(texts)
            return embeddings.tolist()
        except Exception as e:
            logger.error("Failed to generate embeddings", error=str(e))
            raise
    
    async def add_documents(
        self,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """添加文档到向量数据库"""
        try:
            # 生成ID（如果未提供）
            if ids is None:
                ids = [str(uuid.uuid4()) for _ in documents]
            
            # 生成嵌入向量
            embeddings = self.generate_embeddings(documents)
            
            # 添加到集合
            self.collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas or [{}] * len(documents),
                ids=ids
            )
            
            logger.info("Documents added to Chroma", count=len(documents))
            return ids
            
        except Exception as e:
            logger.error("Failed to add documents to Chroma", error=str(e))
            raise
    
    async def search_similar(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """搜索相似文档"""
        try:
            # 生成查询向量
            query_embedding = self.generate_embeddings([query])[0]
            
            # 搜索相似文档
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"]
            )
            
            logger.info("Vector search completed", query=query[:50], results=len(results['documents'][0]))
            
            return {
                'documents': results['documents'][0],
                'metadatas': results['metadatas'][0],
                'distances': results['distances'][0],
                'ids': results['ids'][0]
            }
            
        except Exception as e:
            logger.error("Failed to search similar documents", error=str(e))
            raise
    
    async def update_document(
        self,
        document_id: str,
        document: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """更新文档"""
        try:
            update_data = {'ids': [document_id]}
            
            if document is not None:
                update_data['documents'] = [document]
                update_data['embeddings'] = self.generate_embeddings([document])
            
            if metadata is not None:
                update_data['metadatas'] = [metadata]
            
            self.collection.update(**update_data)
            logger.info("Document updated in Chroma", document_id=document_id)
            return True
            
        except Exception as e:
            logger.error("Failed to update document in Chroma", error=str(e))
            return False
    
    async def delete_documents(self, ids: List[str]) -> bool:
        """删除文档"""
        try:
            self.collection.delete(ids=ids)
            logger.info("Documents deleted from Chroma", count=len(ids))
            return True
            
        except Exception as e:
            logger.error("Failed to delete documents from Chroma", error=str(e))
            return False
    
    async def get_collection_info(self) -> Dict[str, Any]:
        """获取集合信息"""
        try:
            count = self.collection.count()
            return {
                'name': settings.chroma.collection_name,
                'count': count,
                'embedding_model': 'all-MiniLM-L6-v2',
                'dimension': 384
            }
        except Exception as e:
            logger.error("Failed to get collection info", error=str(e))
            return {}
    
    async def get_document_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取单个文档"""
        try:
            results = self.collection.get(
                ids=[document_id],
                include=["documents", "metadatas"]
            )
            
            if not results['ids'] or len(results['ids']) == 0:
                return None
            
            return {
                'id': results['ids'][0],
                'document': results['documents'][0],
                'metadata': results['metadatas'][0]
            }
            
        except Exception as e:
            logger.error(f"Failed to get document by id {document_id}", error=str(e))
            return None
    
    async def search_by_metadata(
        self,
        where: Dict[str, Any],
        n_results: int = 10
    ) -> Dict[str, Any]:
        """根据元数据搜索"""
        try:
            results = self.collection.get(
                where=where,
                limit=n_results,
                include=["documents", "metadatas"]
            )
            
            return {
                'documents': results['documents'],
                'metadatas': results['metadatas'],
                'ids': results['ids']
            }
            
        except Exception as e:
            logger.error("Failed to search by metadata", error=str(e))
            raise


# 全局Chroma客户端实例
_chroma_client: Optional[ChromaClient] = None


async def get_chroma_client() -> ChromaClient:
    """获取Chroma客户端实例"""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = ChromaClient()
    return _chroma_client


async def close_chroma_client():
    """关闭Chroma客户端"""
    global _chroma_client
    if _chroma_client:
        _chroma_client = None
        logger.info("Chroma client closed")