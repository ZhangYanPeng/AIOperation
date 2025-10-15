"""
增强向量服务 - 基于Elasticsearch
支持多维度相似度计算和知识图谱关联
"""
import asyncio
import os
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import time
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.logging import get_logger

logger = get_logger(__name__)

# 使用SimpleElasticsearchClient（统一客户端）
import sys
import os
# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../'))
sys.path.insert(0, project_root)
try:
    from elasticsearch_simple_client import get_elasticsearch_client
    ES_CLIENT_TYPE = "simple"
except Exception as e:
    # 如果导入失败，使用mock客户端
    print(f"无法导入elasticsearch_simple_client: {e}，使用mock客户端")
    async def get_elasticsearch_client():
        return None
    ES_CLIENT_TYPE = "mock"


class SimilarityMetric(str, Enum):
    """相似度计算方法"""
    COSINE = "cosine"  # 余弦相似度
    EUCLIDEAN = "euclidean"  # 欧几里得距离
    MANHATTAN = "manhattan"  # 曼哈顿距离
    SEMANTIC = "semantic"  # 语义相似度
    HYBRID = "hybrid"  # 混合相似度


class KnowledgeType(str, Enum):
    """知识类型"""
    TROUBLESHOOTING = "troubleshooting"
    INTERFACE = "interface"
    BEST_PRACTICE = "best_practice"
    CASE_STUDY = "case_study"
    PROCEDURE = "procedure"
    FAQ = "faq"
    CLASSIFICATION_KNOWLEDGE = "classification_knowledge"  # 问题分类知识库
    DIAGNOSIS_KNOWLEDGE = "diagnosis_knowledge"  # 诊断知识库
    EXECUTION_KNOWLEDGE = "execution_knowledge"  # 执行知识库
    KNOWLEDGE_MANAGEMENT = "knowledge_management"  # 知识管理库
    ANALYSIS_KNOWLEDGE = "analysis_knowledge"  # 分析知识库


@dataclass
class KnowledgeNode:
    """知识图谱节点"""
    id: str
    content: str
    knowledge_type: KnowledgeType
    metadata: Dict[str, Any]
    relationships: List[str]  # 关联节点ID列表
    embedding: Optional[List[float]] = None
    

@dataclass
class SearchResult:
    """搜索结果"""
    id: str
    content: str
    score: float
    metadata: Dict[str, Any]
    knowledge_type: KnowledgeType
    relationships: List[str]
    similarity_breakdown: Dict[str, float]  # 各维度相似度分解


class EnhancedVectorService:
    """增强向量服务 - 基于Elasticsearch
    
    支持功能：
    1. 多维度相似度计算
    2. 知识图谱关联
    3. 语义增强检索
    4. 上下文感知搜索
    5. 知识质量评估
    """
    
    def __init__(self):
        self.es_client = None
        self.tfidf_vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.knowledge_graph = {}  # 知识图谱存储
        self.relationship_cache = {}  # 关系缓存
        self._initialized = False
        
    async def initialize(self):
        """初始化向量服务"""
        if self._initialized:
            return
            
        try:
            self.es_client = await get_elasticsearch_client()
            await self._build_knowledge_graph()
            self._initialized = True
            logger.info("Enhanced vector service (Elasticsearch) initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize enhanced vector service", error=str(e))
            raise
    
    async def _build_knowledge_graph(self):
        """构建知识图谱"""
        try:
            # 从Elasticsearch获取所有文档
            if not self.es_client or not self.es_client.client:
                logger.warning("Elasticsearch client not initialized, skipping knowledge graph build")
                return
            
            # 搜索所有文档
            search_body = {
                "query": {"match_all": {}},
                "size": 10000,
                "_source": {
                    "excludes": ["embedding_vector"]
                }
            }
            
            response = await self.es_client.client.search(
                index=self.es_client.index_name,
                **search_body
            )
            
            # 构建知识节点
            for hit in response["hits"]["hits"]:
                doc_id = hit["_source"].get("document_id", hit["_id"])
                content = hit["_source"].get("content", "")
                metadata = hit["_source"]
                
                # 安全地转换category到KnowledgeType，处理无效值
                category_value = metadata.get('category', 'troubleshooting')
                try:
                    knowledge_type = KnowledgeType(category_value)
                except ValueError:
                    # 如果category值不在枚举中，使用默认值
                    logger.warning(f"Invalid category '{category_value}', using troubleshooting as default")
                    knowledge_type = KnowledgeType.TROUBLESHOOTING
                
                node = KnowledgeNode(
                    id=doc_id,
                    content=content,
                    knowledge_type=knowledge_type,
                    metadata=metadata,
                    relationships=[]
                )
                
                self.knowledge_graph[doc_id] = node
            
            # 计算关联关系
            await self._compute_relationships()
            
            logger.info("Knowledge graph built", 
                       nodes_count=len(self.knowledge_graph),
                       relationships_count=sum(len(node.relationships) for node in self.knowledge_graph.values()))
        
        except Exception as e:
            logger.error("Failed to build knowledge graph", error=str(e))
    
    async def _compute_relationships(self):
        """计算知识节点间的关联关系"""
        try:
            nodes = list(self.knowledge_graph.values())
            
            # 提取所有文档内容用于TF-IDF计算
            documents = [node.content for node in nodes]
            
            if not documents:
                return
            
            # 计算TF-IDF向量
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(documents)
            
            # 计算余弦相似度矩阵
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # 为每个节点找到相关联的节点
            for i, node in enumerate(nodes):
                similarities = similarity_matrix[i]
                
                # 找到相似度超过阈值的节点
                related_indices = np.where(similarities > 0.3)[0]
                
                # 排除自身，按相似度排序
                related_indices = related_indices[related_indices != i]
                related_scores = similarities[related_indices]
                
                # 按相似度降序排序
                sorted_indices = related_indices[np.argsort(related_scores)[::-1]]
                
                # 取前5个最相关的节点
                top_related = sorted_indices[:5]
                node.relationships = [nodes[j].id for j in top_related]
        
        except Exception as e:
            logger.error("Failed to compute relationships", error=str(e))
    
    async def search(
        self,
        query: str,
        top_k: int = 10,
        threshold: float = 0.0,
        similarity_metric: SimilarityMetric = SimilarityMetric.HYBRID,
        filters: Optional[Dict[str, Any]] = None,
        include_relationships: bool = True,
        tags: Optional[List[str]] = None
    ) -> List[SearchResult]:
        """增强搜索功能
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            threshold: 最低分数阈值
            similarity_metric: 相似度计算方法
            filters: 其他过滤条件
            include_relationships: 是否包含关系
            tags: 标签过滤列表（新增）
        """
        await self.initialize()
        
        try:
            if not self.es_client:
                logger.error("Elasticsearch client not initialized")
                return []
            
            # 使用Elasticsearch进行搜索（带标签过滤）
            if tags:
                # 使用标签过滤搜索
                es_results = await self.search_by_tags(
                    query=query,
                    tags=tags,
                    max_results=top_k * 2,
                    min_score=threshold
                )
            else:
                # 常规搜索
                es_results = await self.es_client.search_similar(
                    query=query,
                    max_results=top_k * 2,
                    min_score=threshold
                )
            
            # 转换为增强搜索结果
            enhanced_results = []
            
            for result in es_results:
                # 使用id字段，因为elasticsearch_simple_client返回的是id而不是document_id
                doc_id = result.get("id", result.get("document_id", ""))
                content = result.get("content", result.get("matched_content", ""))
                metadata = {
                    "filename": result.get("filename", ""),
                    "title": result.get("title", ""),
                    "category": result.get("category", ""),
                    "tags": result.get("tags", []),
                    "upload_time": result.get("upload_time", ""),
                }
                
                # 获取关联关系
                relationships = []
                if include_relationships and doc_id in self.knowledge_graph:
                    relationships = self.knowledge_graph[doc_id].relationships
                
                # 安全地转换category到KnowledgeType
                category_value = metadata.get('category', 'troubleshooting')
                try:
                    knowledge_type = KnowledgeType(category_value)
                except ValueError:
                    logger.warning(f"Invalid category '{category_value}' in search result, using troubleshooting as default")
                    knowledge_type = KnowledgeType.TROUBLESHOOTING
                
                search_result = SearchResult(
                    id=doc_id,
                    content=content,
                    score=result.get("similarity_score", 0.0),
                    metadata=metadata,
                    knowledge_type=knowledge_type,
                    relationships=relationships,
                    similarity_breakdown={"elasticsearch": result.get("similarity_score", 0.0)}
                )
                
                enhanced_results.append(search_result)
            
            # 按综合评分排序
            enhanced_results.sort(key=lambda x: x.score, reverse=True)
            
            # 返回top_k结果
            return enhanced_results[:top_k]
            
        except Exception as e:
            logger.error("Enhanced search failed", error=str(e))
            return []
    
    async def search_by_tags(
        self,
        query: str,
        tags: List[str],
        max_results: int = 20,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """基于标签过滤的搜索
        
        Args:
            query: 查询字符串
            tags: 标签列表
            max_results: 最大结果数
            min_score: 最低分数
        
        Returns:
            搜索结果列表
        """
        try:
            if not self.es_client or not self.es_client.client:
                logger.error("Elasticsearch client not initialized")
                return []
            
            # 构建带标签过滤的查询
            search_body = {
                "query": {
                    "bool": {
                        "must": [
                            {
                                "multi_match": {
                                    "query": query,
                                    "fields": ["title^2", "content", "filename"],
                                    "type": "best_fields"
                                }
                            }
                        ],
                        "filter": [
                            {
                                "terms": {
                                    "tags": tags
                                }
                            }
                        ]
                    }
                },
                "size": max_results,
                "min_score": min_score,
                "_source": {
                    "excludes": ["embedding_vector"]
                }
            }
            
            logger.info(
                "Searching with tag filter",
                query=query,
                tags=tags,
                max_results=max_results
            )
            
            response = await self.es_client.client.search(
                index=self.es_client.index_name,
                **search_body
            )
            
            results = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                results.append({
                    "id": hit["_id"],
                    "content": source.get("content", ""),
                    "similarity_score": hit["_score"],
                    "filename": source.get("filename", ""),
                    "title": source.get("title", ""),
                    "category": source.get("category", ""),
                    "tags": source.get("tags", []),
                    "upload_time": source.get("upload_time", "")
                })
            
            logger.info(
                "Tag-filtered search completed",
                results_count=len(results),
                tags=tags
            )
            
            return results
            
        except Exception as e:
            logger.error("Tag-filtered search failed", error=str(e), tags=tags)
            return []
    
    async def add_document(
        self,
        document_id: str,
        file_path: Optional[str] = None,
        filename: Optional[str] = None,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        knowledge_type: KnowledgeType = KnowledgeType.TROUBLESHOOTING
    ) -> bool:
        """添加文档并更新知识图谱"""
        await self.initialize()
        
        try:
            # 如果提供了文件路径，读取文件内容
            if file_path and not content:
                if os.path.exists(file_path):
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                else:
                    logger.error(f"File not found: {file_path}")
                    return False
            
            if not content:
                logger.error("No content provided")
                return False
            
            # 准备元数据
            if metadata is None:
                metadata = {}
            if filename:
                metadata['filename'] = filename
            
            # 添加到Elasticsearch - 兼容两种客户端
            if not self.es_client:
                logger.error("Elasticsearch client not initialized")
                return False
            
            success = await self.es_client.add_document(
                doc_id=document_id,
                metadata=metadata,
                content=content
            )
            
            if not success:
                return False
            
            # 添加到知识图谱
            node = KnowledgeNode(
                id=document_id,
                content=content,
                knowledge_type=knowledge_type,
                metadata=metadata,
                relationships=[]
            )
            
            self.knowledge_graph[document_id] = node
            
            return True
            
        except Exception as e:
            logger.error("Failed to add document", error=str(e))
            return False
    
    async def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """获取文档详情"""
        await self.initialize()
        
        try:
            if not self.es_client or not self.es_client.client:
                logger.error("Elasticsearch client not initialized")
                return None
            
            # 处理文档ID格式 - 如果已经有doc_前缀就不再添加
            es_doc_id = document_id if document_id.startswith("doc_") else f"doc_{document_id}"
            
            # 从Elasticsearch获取文档
            try:
                response = await self.es_client.client.get(
                    index=self.es_client.index_name,
                    id=es_doc_id
                )
                
                source = response["_source"]
                
                return {
                    'id': es_doc_id,  # 使用ES的_id作为前端的id
                    'document_id': es_doc_id,  # 兼容性
                    'content': source.get("content", ""),
                    'metadata': {
                        "filename": source.get("filename", ""),
                        "title": source.get("title", ""),
                        "category": source.get("category", ""),
                        "tags": source.get("tags", []),
                        "upload_time": source.get("upload_time", ""),
                        "file_size": source.get("file_size", 0),
                        "user_id": "anonymous",
                    },
                    'filename': source.get("filename", ""),
                    'file_name': source.get("filename", ""),  # 前端使用file_name
                    'title': source.get("title", source.get("filename", "")),
                    'category': source.get("category", ""),
                    'tags': source.get("tags", []),
                    'upload_time': source.get("upload_time", ""),
                    'size': source.get("file_size", 0),
                    'file_size': source.get("file_size", 0),  # 兼容性
                    'status': source.get("status", "completed"),
                    'user_id': "anonymous",
                    'knowledge_type': source.get("category", "troubleshooting"),
                    'relationships': []
                }
            except Exception as e:
                logger.warning(f"Document {document_id} not found in Elasticsearch: {e}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to get document {document_id}", error=str(e))
            return None
    
    async def list_documents(
        self,
        user_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """列出文档"""
        await self.initialize()
        
        try:
            if not self.es_client or not self.es_client.client:
                logger.error("Elasticsearch client not initialized")
                return []
            
            # 构建查询
            query = {"match_all": {}}
            if category:
                query = {"term": {"category": category}}
            
            # 计算分页
            from_index = (page - 1) * page_size
            
            search_body = {
                "query": query,
                "from": from_index,
                "size": page_size,
                "_source": {
                    "excludes": ["embedding_vector", "content"]
                },
                "sort": [{"upload_time": {"order": "desc"}}]
            }
            
            response = await self.es_client.client.search(
                index=self.es_client.index_name,
                **search_body
            )
            
            documents = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                # 使用ES的_id作为document_id，确保和删除时一致
                es_doc_id = hit["_id"]
                documents.append({
                    'id': es_doc_id,  # 前端期望的id字段
                    'document_id': es_doc_id,  # 兼容性
                    'filename': source.get("filename", ""),
                    'file_name': source.get("filename", ""),  # 前端使用file_name
                    'category': source.get("category", ""),
                    'title': source.get("title", source.get("filename", "")),
                    'tags': source.get("tags", []),
                    'upload_time': source.get("upload_time", ""),
                    'size': source.get("file_size", 0),
                    'file_size': source.get("file_size", 0),  # 兼容性
                    'status': source.get("status", "completed"),
                    'user_id': "anonymous"
                })
            
            return documents
            
        except Exception as e:
            logger.error("Failed to list documents", error=str(e))
            return []
    
    async def update_document_metadata(
        self,
        document_id: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """更新文档元数据"""
        await self.initialize()
        
        try:
            if not self.es_client:
                logger.error("Elasticsearch client not initialized")
                return False
            
            # 检查是否有update_document方法 (SimpleElasticsearchClient)
            if hasattr(self.es_client, 'update_document'):
                update_data = {}
                if metadata.get("title") is not None:
                    update_data["title"] = metadata.get("title")
                if metadata.get("category") is not None:
                    update_data["category"] = metadata.get("category")
                if metadata.get("tags") is not None:
                    update_data["tags"] = metadata.get("tags")
                update_data["updated_at"] = datetime.now().isoformat()
                
                success = await self.es_client.update_document(
                    doc_id=f"doc_{document_id}",
                    update_data=update_data
                )
            else:
                # 兜底方案 - 记录错误但不抛出异常
                logger.error("update_document method not available")
                return False
            
            if success:
                # 更新知识图谱中的元数据
                if document_id in self.knowledge_graph:
                    self.knowledge_graph[document_id].metadata.update(metadata)
                
                logger.info(f"Document {document_id} metadata updated successfully")
                return True
            else:
                logger.error(f"Failed to update document {document_id} in Elasticsearch")
                return False
            
        except Exception as e:
            logger.error(f"Failed to update document metadata for {document_id}", error=str(e))
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """删除文档"""
        await self.initialize()
        
        try:
            if not self.es_client or not self.es_client.client:
                logger.error("Elasticsearch client not initialized")
                return False
            
            # 处理文档ID格式 - 如果已经有doc_前缀就不再添加
            es_doc_id = document_id if document_id.startswith("doc_") else f"doc_{document_id}"
            
            # 从Elasticsearch删除
            await self.es_client.client.delete(
                index=self.es_client.index_name,
                id=es_doc_id
            )
            
            # 从知识图谱删除 - 使用原始document_id（去掉doc_前缀）
            clean_document_id = document_id.replace("doc_", "") if document_id.startswith("doc_") else document_id
            if clean_document_id in self.knowledge_graph:
                del self.knowledge_graph[clean_document_id]
            
            logger.info(f"Document {document_id} deleted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}", error=str(e))
            return False
    
    async def reindex_document(self, document_id: str, file_path: str) -> bool:
        """重新索引文档"""
        await self.initialize()
        
        try:
            # 获取原文档信息
            old_doc = await self.get_document(document_id)
            if not old_doc:
                logger.error(f"Document {document_id} not found")
                return False
            
            # 读取文件内容
            if not os.path.exists(file_path):
                logger.error(f"File not found: {file_path}")
                return False
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 删除旧文档
            await self.delete_document(document_id)
            
            # 重新添加文档
            metadata = old_doc.get('metadata', {})
            success = await self.add_document(
                document_id=document_id,
                content=content,
                metadata=metadata
            )
            
            if success:
                logger.info(f"Document {document_id} reindexed successfully")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to reindex document {document_id}", error=str(e))
            return False
    
    async def get_stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """获取知识库统计信息"""
        await self.initialize()
        
        try:
            if not self.es_client or not self.es_client.client:
                logger.error("Elasticsearch client not initialized")
                return {
                    'total_documents': 0,
                    'total_chunks': 0,
                    'categories': {},
                    'knowledge_graph_nodes': 0
                }
            
            # 获取总文档数
            count_response = await self.es_client.client.count(
                index=self.es_client.index_name
            )
            total_docs = count_response.get("count", 0)
            
            # 统计分类
            agg_body = {
                "size": 0,
                "aggs": {
                    "categories": {
                        "terms": {
                            "field": "category",
                            "size": 100
                        }
                    }
                }
            }
            
            agg_response = await self.es_client.client.search(
                index=self.es_client.index_name,
                **agg_body
            )
            
            categories = {}
            for bucket in agg_response.get("aggregations", {}).get("categories", {}).get("buckets", []):
                categories[bucket["key"]] = bucket["doc_count"]
            
            return {
                'total_documents': total_docs,
                'total_chunks': total_docs,
                'categories': categories,
                'knowledge_graph_nodes': len(self.knowledge_graph)
            }
            
        except Exception as e:
            logger.error("Failed to get knowledge stats", error=str(e))
            return {
                'total_documents': 0,
                'total_chunks': 0,
                'categories': {},
                'knowledge_graph_nodes': 0
            }


# 全局VectorService实例
_vector_service: Optional[EnhancedVectorService] = None


async def get_vector_service() -> EnhancedVectorService:
    """获取向量服务实例"""
    global _vector_service
    if _vector_service is None:
        _vector_service = EnhancedVectorService()
        await _vector_service.initialize()
    return _vector_service
