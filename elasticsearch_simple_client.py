#!/usr/bin/env python3
"""
简单的Elasticsearch客户端实现
用于替代复杂的后端Elasticsearch服务
"""
import asyncio
import time
from typing import Dict, Any, List, Optional, Union
from elasticsearch import Elasticsearch, AsyncElasticsearch
import json
from datetime import datetime


class SimpleElasticsearchClient:
    """简单的Elasticsearch客户端"""
    
    def __init__(self, hosts: Optional[List[str]] = None):
        self.hosts = hosts or ["http://localhost:9200"]
        self.client: Optional[AsyncElasticsearch] = None
        self.index_name = "aioperation_documents"
        self.initialized = False
        
    async def initialize(self):
        """初始化客户端"""
        try:
            self.client = AsyncElasticsearch(hosts=self.hosts)
            
            # 测试连接
            if self.client:
                health = await self.client.cluster.health()
                print(f"✅ Elasticsearch连接成功: {health['status']}")
            
            # 创建索引（如果不存在）
            await self.ensure_index()
            
            self.initialized = True
            print(f"✅ Elasticsearch客户端初始化完成")
            return True
            
        except Exception as e:
            print(f"❌ Elasticsearch连接失败: {e}")
            self.initialized = False
            return False
    
    async def ensure_index(self):
        """确保索引存在"""
        try:
            if not self.client:
                return
                
            exists = await self.client.indices.exists(index=self.index_name)
            if not exists:
                # 创建索引映射
                mapping = {
                    "mappings": {
                        "properties": {
                            "title": {"type": "text", "analyzer": "standard"},
                            "filename": {"type": "keyword"},
                            "content": {"type": "text", "analyzer": "standard"},
                            "category": {"type": "keyword"},
                            "tags": {"type": "keyword"},
                            "upload_time": {"type": "date"},
                            "file_size": {"type": "integer"},
                            "status": {"type": "keyword"},
                            "chunks": {
                                "type": "nested",
                                "properties": {
                                    "content": {"type": "text", "analyzer": "standard"},
                                    "chunk_id": {"type": "keyword"}
                                }
                            }
                        }
                    }
                }
                
                await self.client.indices.create(
                    index=self.index_name,
                    mappings=mapping["mappings"],
                    settings=mapping["settings"]
                )
                print(f"✅ 创建索引: {self.index_name}")
            else:
                print(f"✅ 索引已存在: {self.index_name}")
                
        except Exception as e:
            print(f"❌ 索引创建失败: {e}")
    
    async def add_document(self, doc_id: str, metadata: Dict[str, Any], content: str) -> bool:
        """添加文档"""
        try:
            if not self.initialized or not self.client:
                return False
                
            doc = {
                **metadata,
                "content": content,
                "status": "completed",
                "indexed_at": datetime.now().isoformat()
            }
            
            result = await self.client.index(
                index=self.index_name,
                id=doc_id,
                document=doc
            )
            
            print(f"✅ 文档已添加: {doc_id}")
            return True
            
        except Exception as e:
            print(f"❌ 添加文档失败: {e}")
            return False
    
    async def add_document_chunks(self, doc_id: str, chunks: List[str], metadata: Dict[str, Any]):
        """添加文档分块"""
        try:
            if not self.initialized or not self.client:
                return False
                
            # 将分块添加到文档中
            chunks_data = [
                {"content": chunk, "chunk_id": f"{doc_id}_chunk_{i}"}
                for i, chunk in enumerate(chunks)
            ]
            
            await self.client.update(
                index=self.index_name,
                id=doc_id,
                doc={
                    "chunks": chunks_data,
                    "chunks_count": len(chunks),
                    "status": "completed"
                }
            )
            
            print(f"✅ 文档分块已添加: {doc_id}, 分块数: {len(chunks)}")
            return True
            
        except Exception as e:
            print(f"❌ 添加分块失败: {e}")
            return False
    
    async def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取文档"""
        try:
            if not self.initialized or not self.client:
                return None
                
            result = await self.client.get(index=self.index_name, id=doc_id)
            return result['_source']
            
        except Exception as e:
            print(f"❌ 获取文档失败: {e}")
            return None
    
    async def get_documents(self) -> List[Dict[str, Any]]:
        """获取所有文档"""
        try:
            if not self.initialized or not self.client:
                return []
                
            result = await self.client.search(
                index=self.index_name,
                query={"match_all": {}},
                size=100,
                sort=[{"upload_time": {"order": "desc"}}]
            )
            
            documents = []
            for hit in result['hits']['hits']:
                doc = hit['_source']
                doc['id'] = hit['_id']
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            print(f"❌ 获取文档列表失败: {e}")
            return []
    
    async def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        try:
            if not self.initialized or not self.client:
                return False
                
            await self.client.delete(index=self.index_name, id=doc_id)
            print(f"✅ 文档已删除: {doc_id}")
            return True
            
        except Exception as e:
            print(f"❌ 删除文档失败: {e}")
            return False
    
    async def update_document(self, doc_id: str, update_data: Dict[str, Any]) -> bool:
        """更新文档"""
        try:
            if not self.initialized or not self.client:
                return False
                
            await self.client.update(
                index=self.index_name,
                id=doc_id,
                doc=update_data
            )
            print(f"✅ 文档已更新: {doc_id}")
            return True
            
        except Exception as e:
            print(f"❌ 更新文档失败: {e}")
            return False
    
    async def search_similar(self, query: str, max_results: int = 10, min_score: float = 0.0) -> List[Dict[str, Any]]:
        """搜索相似文档（优化版）"""
        try:
            if not self.initialized or not self.client:
                return []
            
            # 优化查询参数：
            # 1. 限制size避免过多结果
            # 2. 设置min_score提高相关性
            # 3. 排除大字段减少传输时间
            # 4. 设置timeout防止长时间等待
            result = await self.client.search(
                index=self.index_name,
                query={
                    "multi_match": {
                        "query": query,
                        "fields": ["title^2", "content", "filename"],
                        "type": "best_fields"
                    }
                },
                size=min(max_results, 20),  # 限制最大结果数
                min_score=max(min_score, 0.1),  # 设置最低相关性阈值
                _source={"excludes": ["embedding_vector"]},  # 排除大字段
                timeout="5s"  # 设置查询超时
            )
            
            documents = []
            for hit in result['hits']['hits']:
                doc = hit['_source']
                doc['id'] = hit['_id']
                doc['similarity_score'] = hit['_score']
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            print(f"❌ 搜索文档失败: {e}")
            return []
    
    async def get_index_info(self) -> Dict[str, Any]:
        """获取索引信息"""
        try:
            if not self.initialized or not self.client:
                return {}
                
            stats = await self.client.indices.stats(index=self.index_name)
            count = await self.client.count(index=self.index_name)
            
            return {
                "documents_count": count.get('count', 0),
                "index_size": stats['indices'][self.index_name]['total']['store']['size_in_bytes'],
                "index_name": self.index_name
            }
            
        except Exception as e:
            print(f"❌ 获取索引信息失败: {e}")
            return {}
    
    async def close(self):
        """关闭客户端"""
        if self.client:
            await self.client.close()


# 全局客户端实例
_elasticsearch_client = None


async def get_elasticsearch_client():
    """获取Elasticsearch客户端实例"""
    global _elasticsearch_client
    
    if _elasticsearch_client is None:
        _elasticsearch_client = SimpleElasticsearchClient()
        success = await _elasticsearch_client.initialize()
        if not success:
            _elasticsearch_client = None
            raise Exception("Elasticsearch初始化失败")
    
    return _elasticsearch_client


if __name__ == "__main__":
    # 测试客户端
    async def test():
        client = await get_elasticsearch_client()
        
        # 测试添加文档
        await client.add_document(
            "test_doc_1",
            {
                "title": "测试文档",
                "filename": "test.md",
                "category": "test",
                "tags": ["test"],
                "upload_time": datetime.now().isoformat(),
                "file_size": 100
            },
            "这是一个测试文档的内容"
        )
        
        # 测试获取文档
        doc = await client.get_document("test_doc_1")
        print(f"获取的文档: {doc}")
        
        # 测试搜索
        results = await client.search_similar("测试")
        print(f"搜索结果: {results}")
        
        await client.close()
    
    asyncio.run(test())
