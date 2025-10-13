"""
Elasticsearch服务
统一的Elasticsearch集成服务，支持知识库存储和向量检索
"""
from typing import Dict, List, Any, Optional
from elasticsearch import Elasticsearch, AsyncElasticsearch
from elasticsearch.helpers import async_bulk, async_scan
from datetime import datetime
import json
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class ElasticsearchService:
    """Elasticsearch服务"""
    
    def __init__(self):
        """初始化Elasticsearch客户端"""
        self.es_host = getattr(settings, 'ELASTICSEARCH_HOST', 'localhost')
        self.es_port = getattr(settings, 'ELASTICSEARCH_PORT', 9200)
        
        # 同步客户端
        self.es = Elasticsearch(
            hosts=[f'http://{self.es_host}:{self.es_port}'],
            timeout=30,
            max_retries=3,
            retry_on_timeout=True
        )
        
        # 异步客户端
        self.async_es = AsyncElasticsearch(
            hosts=[f'http://{self.es_host}:{self.es_port}'],
            timeout=30,
            max_retries=3,
            retry_on_timeout=True
        )
        
        # 索引映射定义
        self.index_mappings = {
            "knowledge_entries": self._get_knowledge_entries_mapping(),
            "knowledge_categories": self._get_knowledge_categories_mapping(),
            "classification_rules": self._get_classification_rules_mapping(),
            "agent_mappings": self._get_agent_mappings_mapping(),
            "session_data": self._get_session_data_mapping(),
            "execution_logs": self._get_execution_logs_mapping()
        }
        
        logger.info(f"Elasticsearch服务初始化完成: {self.es_host}:{self.es_port}")
    
    def _get_knowledge_entries_mapping(self) -> Dict[str, Any]:
        """知识条目索引映射"""
        return {
            "mappings": {
                "properties": {
                    "title": {
                        "type": "text",
                        "analyzer": "ik_max_word",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "ik_max_word"
                    },
                    "content_vector": {
                        "type": "dense_vector",
                        "dims": 768,
                        "index": True,
                        "similarity": "cosine"
                    },
                    "title_vector": {
                        "type": "dense_vector",
                        "dims": 768,
                        "index": True,
                        "similarity": "cosine"
                    },
                    "category": {
                        "type": "keyword"
                    },
                    "agent_type": {
                        "type": "keyword"
                    },
                    "tags": {
                        "type": "keyword"
                    },
                    "diagnosis_type": {
                        "type": "keyword"
                    },
                    "parameters": {
                        "type": "object",
                        "enabled": True
                    },
                    "quality_score": {
                        "type": "float"
                    },
                    "priority": {
                        "type": "integer"
                    },
                    "chunk_type": {
                        "type": "keyword"
                    },
                    "chunk_index": {
                        "type": "integer"
                    },
                    "document_id": {
                        "type": "keyword"
                    },
                    "created_at": {
                        "type": "date"
                    },
                    "updated_at": {
                        "type": "date"
                    }
                }
            },
            "settings": {
                "number_of_shards": 3,
                "number_of_replicas": 1,
                "analysis": {
                    "analyzer": {
                        "ik_max_word": {
                            "type": "custom",
                            "tokenizer": "ik_max_word"
                        }
                    }
                }
            }
        }
    
    def _get_knowledge_categories_mapping(self) -> Dict[str, Any]:
        """知识库分类索引映射"""
        return {
            "mappings": {
                "properties": {
                    "category_name": {"type": "keyword"},
                    "display_name": {"type": "text"},
                    "description": {"type": "text"},
                    "agent_type": {"type": "keyword"},
                    "document_count": {"type": "integer"},
                    "is_active": {"type": "boolean"},
                    "created_at": {"type": "date"}
                }
            }
        }
    
    def _get_classification_rules_mapping(self) -> Dict[str, Any]:
        """分类规则索引映射"""
        return {
            "mappings": {
                "properties": {
                    "rule_name": {"type": "keyword"},
                    "pattern": {
                        "type": "text",
                        "analyzer": "ik_max_word"
                    },
                    "diagnosis_type": {"type": "keyword"},
                    "priority": {"type": "integer"},
                    "parameters_template": {
                        "type": "object",
                        "enabled": True
                    },
                    "confidence_threshold": {"type": "float"},
                    "examples": {"type": "text"},
                    "is_active": {"type": "boolean"},
                    "created_at": {"type": "date"}
                }
            }
        }
    
    def _get_agent_mappings_mapping(self) -> Dict[str, Any]:
        """智能体映射索引映射"""
        return {
            "mappings": {
                "properties": {
                    "agent_type": {"type": "keyword"},
                    "allowed_categories": {"type": "keyword"},
                    "priority_order": {"type": "keyword"},
                    "search_restrictions": {
                        "type": "object",
                        "enabled": True
                    },
                    "description": {"type": "text"},
                    "is_active": {"type": "boolean"}
                }
            }
        }
    
    def _get_session_data_mapping(self) -> Dict[str, Any]:
        """会话数据索引映射"""
        return {
            "mappings": {
                "properties": {
                    "session_id": {"type": "keyword"},
                    "user_id": {"type": "keyword"},
                    "problem_description": {"type": "text"},
                    "classification_result": {
                        "type": "object",
                        "enabled": True
                    },
                    "context": {
                        "type": "object",
                        "enabled": True
                    },
                    "status": {"type": "keyword"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"}
                }
            }
        }
    
    def _get_execution_logs_mapping(self) -> Dict[str, Any]:
        """执行日志索引映射"""
        return {
            "mappings": {
                "properties": {
                    "session_id": {"type": "keyword"},
                    "agent_type": {"type": "keyword"},
                    "action_type": {"type": "keyword"},
                    "action_config": {
                        "type": "object",
                        "enabled": True
                    },
                    "result": {
                        "type": "object",
                        "enabled": True
                    },
                    "status": {"type": "keyword"},
                    "duration_ms": {"type": "integer"},
                    "error_message": {"type": "text"},
                    "created_at": {"type": "date"}
                }
            }
        }
    
    async def create_indices(self) -> Dict[str, bool]:
        """创建所有索引"""
        results = {}
        
        for index_name, mapping in self.index_mappings.items():
            try:
                # 检查索引是否存在
                exists = await self.async_es.indices.exists(index=index_name)
                
                if not exists:
                    # 创建索引
                    await self.async_es.indices.create(
                        index=index_name,
                        body=mapping
                    )
                    logger.info(f"Created index: {index_name}")
                    results[index_name] = True
                else:
                    logger.info(f"Index already exists: {index_name}")
                    results[index_name] = True
                    
            except Exception as e:
                logger.error(f"Failed to create index {index_name}: {e}")
                results[index_name] = False
        
        return results
    
    async def index_document(
        self,
        index: str,
        doc_id: str,
        document: Dict[str, Any]
    ) -> bool:
        """索引单个文档"""
        try:
            await self.async_es.index(
                index=index,
                id=doc_id,
                document=document
            )
            return True
        except Exception as e:
            logger.error(f"Failed to index document: {e}")
            return False
    
    async def bulk_index(
        self,
        index: str,
        documents: List[Dict[str, Any]],
        id_field: str = "id"
    ) -> Dict[str, Any]:
        """批量索引文档"""
        actions = []
        for doc in documents:
            action = {
                "_index": index,
                "_id": doc.get(id_field),
                "_source": doc
            }
            actions.append(action)
        
        try:
            success, failed = await async_bulk(
                self.async_es,
                actions,
                chunk_size=500,
                raise_on_error=False
            )
            
            return {
                "success": success,
                "failed": len(failed) if failed else 0,
                "total": len(documents)
            }
        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")
            return {
                "success": 0,
                "failed": len(documents),
                "total": len(documents),
                "error": str(e)
            }
    
    async def search(
        self,
        index: str,
        query: Dict[str, Any],
        size: int = 10,
        from_: int = 0
    ) -> Dict[str, Any]:
        """搜索文档"""
        try:
            response = await self.async_es.search(
                index=index,
                body=query,
                size=size,
                from_=from_
            )
            
            return {
                "total": response["hits"]["total"]["value"],
                "hits": [
                    {
                        "id": hit["_id"],
                        "score": hit["_score"],
                        "source": hit["_source"]
                    }
                    for hit in response["hits"]["hits"]
                ]
            }
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {"total": 0, "hits": [], "error": str(e)}
    
    async def vector_search(
        self,
        index: str,
        vector: List[float],
        vector_field: str = "content_vector",
        size: int = 10,
        filter_query: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """向量搜索"""
        query = {
            "knn": {
                "field": vector_field,
                "query_vector": vector,
                "k": size,
                "num_candidates": size * 10
            }
        }
        
        if filter_query:
            query["filter"] = filter_query
        
        return await self.search(index, {"query": query}, size=size)
    
    async def get_document(self, index: str, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取单个文档"""
        try:
            response = await self.async_es.get(index=index, id=doc_id)
            return response["_source"]
        except Exception as e:
            logger.error(f"Failed to get document: {e}")
            return None
    
    async def delete_document(self, index: str, doc_id: str) -> bool:
        """删除文档"""
        try:
            await self.async_es.delete(index=index, id=doc_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            return False
    
    async def update_document(
        self,
        index: str,
        doc_id: str,
        updates: Dict[str, Any]
    ) -> bool:
        """更新文档"""
        try:
            await self.async_es.update(
                index=index,
                id=doc_id,
                body={"doc": updates}
            )
            return True
        except Exception as e:
            logger.error(f"Failed to update document: {e}")
            return False
    
    async def close(self):
        """关闭连接"""
        await self.async_es.close()


# 全局服务实例
_es_service: Optional[ElasticsearchService] = None


def get_es_service() -> ElasticsearchService:
    """获取Elasticsearch服务实例"""
    global _es_service
    if _es_service is None:
        _es_service = ElasticsearchService()
    return _es_service
