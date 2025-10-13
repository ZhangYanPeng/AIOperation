"""
数据迁移脚本：从SQLite/Chroma迁移到Elasticsearch
"""
import asyncio
import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.elasticsearch_service import get_es_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class DataMigrator:
    """数据迁移器"""
    
    def __init__(self, sqlite_db_path: str):
        self.sqlite_db_path = sqlite_db_path
        self.es_service = get_es_service()
        self.migration_stats = {
            "documents": 0,
            "chunks": 0,
            "categories": 0,
            "mappings": 0,
            "errors": []
        }
    
    async def migrate_all(self) -> Dict[str, Any]:
        """执行完整迁移"""
        logger.info("开始数据迁移...")
        
        # 1. 创建Elasticsearch索引
        logger.info("步骤1: 创建Elasticsearch索引")
        index_results = await self.es_service.create_indices()
        logger.info(f"索引创建结果: {index_results}")
        
        # 2. 迁移知识库文档
        logger.info("步骤2: 迁移知识库文档")
        doc_results = await self.migrate_knowledge_documents()
        logger.info(f"文档迁移结果: {doc_results}")
        
        # 3. 迁移知识库分片
        logger.info("步骤3: 迁移知识库分片")
        chunk_results = await self.migrate_knowledge_chunks()
        logger.info(f"分片迁移结果: {chunk_results}")
        
        # 4. 迁移分类规则
        logger.info("步骤4: 迁移分类规则")
        rule_results = await self.migrate_classification_rules()
        logger.info(f"分类规则迁移结果: {rule_results}")
        
        # 5. 迁移智能体映射
        logger.info("步骤5: 迁移智能体映射")
        mapping_results = await self.migrate_agent_mappings()
        logger.info(f"智能体映射迁移结果: {mapping_results}")
        
        logger.info("数据迁移完成!")
        logger.info(f"迁移统计: {self.migration_stats}")
        
        return {
            "success": True,
            "stats": self.migration_stats,
            "index_results": index_results,
            "document_results": doc_results,
            "chunk_results": chunk_results,
            "rule_results": rule_results,
            "mapping_results": mapping_results
        }
    
    async def migrate_knowledge_documents(self) -> Dict[str, Any]:
        """迁移知识库文档"""
        try:
            conn = sqlite3.connect(self.sqlite_db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 查询所有文档
            cursor.execute("""
                SELECT id, title, content, document_type, category, 
                       agent_type, tags, quality_score, priority,
                       created_at, updated_at
                FROM knowledge_documents
                WHERE is_deleted = 0
            """)
            
            documents = []
            for row in cursor.fetchall():
                doc = {
                    "id": row["id"],
                    "title": row["title"],
                    "content": row["content"],
                    "document_type": row["document_type"],
                    "category": row["category"],
                    "agent_type": row["agent_type"],
                    "tags": json.loads(row["tags"]) if row["tags"] else [],
                    "quality_score": row["quality_score"] or 0.0,
                    "priority": row["priority"] or 1,
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"]
                }
                documents.append(doc)
            
            conn.close()
            
            # 批量索引到Elasticsearch
            if documents:
                result = await self.es_service.bulk_index(
                    index="knowledge_entries",
                    documents=documents,
                    id_field="id"
                )
                self.migration_stats["documents"] = result["success"]
                return result
            
            return {"success": 0, "total": 0}
            
        except Exception as e:
            logger.error(f"文档迁移失败: {e}")
            self.migration_stats["errors"].append(f"文档迁移错误: {str(e)}")
            return {"success": 0, "error": str(e)}
    
    async def migrate_knowledge_chunks(self) -> Dict[str, Any]:
        """迁移知识库分片"""
        try:
            conn = sqlite3.connect(self.sqlite_db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 查询所有分片
            cursor.execute("""
                SELECT c.id, c.document_id, c.chunk_index, c.content,
                       c.chunk_type, c.weight, c.keywords,
                       d.category, d.agent_type, d.title as document_title
                FROM knowledge_chunks c
                JOIN knowledge_documents d ON c.document_id = d.id
                WHERE c.is_deleted = 0 AND d.is_deleted = 0
            """)
            
            chunks = []
            for row in cursor.fetchall():
                chunk = {
                    "id": row["id"],
                    "document_id": row["document_id"],
                    "document_title": row["document_title"],
                    "chunk_index": row["chunk_index"],
                    "content": row["content"],
                    "chunk_type": row["chunk_type"],
                    "category": row["category"],
                    "agent_type": row["agent_type"],
                    "weight": row["weight"] or 1.0,
                    "keywords": json.loads(row["keywords"]) if row["keywords"] else [],
                    "created_at": datetime.now().isoformat()
                }
                chunks.append(chunk)
            
            conn.close()
            
            # 批量索引到Elasticsearch
            if chunks:
                result = await self.es_service.bulk_index(
                    index="knowledge_entries",
                    documents=chunks,
                    id_field="id"
                )
                self.migration_stats["chunks"] = result["success"]
                return result
            
            return {"success": 0, "total": 0}
            
        except Exception as e:
            logger.error(f"分片迁移失败: {e}")
            self.migration_stats["errors"].append(f"分片迁移错误: {str(e)}")
            return {"success": 0, "error": str(e)}
    
    async def migrate_classification_rules(self) -> Dict[str, Any]:
        """迁移分类规则（从知识库文档创建）"""
        try:
            # 读取问题分类规则文档
            classification_doc_path = Path(__file__).parent.parent.parent.parent / \
                                     "knowledge_base/classification/problem_type_classification.md"
            
            if not classification_doc_path.exists():
                logger.warning(f"分类规则文档不存在: {classification_doc_path}")
                return {"success": 0, "total": 0}
            
            with open(classification_doc_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 创建分类规则文档
            rules = [
                {
                    "id": "rule_website_access",
                    "rule_name": "website_access_classification",
                    "pattern": "域名|URL|网站|打不开|访问|无法连接",
                    "diagnosis_type": "website_access",
                    "priority": 1,
                    "parameters_template": {"domain": ""},
                    "confidence_threshold": 0.95,
                    "examples": content,
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                },
                {
                    "id": "rule_network_connectivity",
                    "rule_name": "network_connectivity_classification",
                    "pattern": "ping|IP地址|连通性|网络连接",
                    "diagnosis_type": "network_connectivity",
                    "priority": 2,
                    "parameters_template": {"target": ""},
                    "confidence_threshold": 0.90,
                    "examples": content,
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                },
                {
                    "id": "rule_service_health",
                    "rule_name": "service_health_classification",
                    "pattern": "服务|端口|MySQL|SSH|HTTP",
                    "diagnosis_type": "service_health",
                    "priority": 3,
                    "parameters_template": {"service_name": "", "port": 0},
                    "confidence_threshold": 0.85,
                    "examples": content,
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                }
            ]
            
            # 批量索引
            result = await self.es_service.bulk_index(
                index="classification_rules",
                documents=rules,
                id_field="id"
            )
            
            self.migration_stats["categories"] = result["success"]
            return result
            
        except Exception as e:
            logger.error(f"分类规则迁移失败: {e}")
            self.migration_stats["errors"].append(f"分类规则迁移错误: {str(e)}")
            return {"success": 0, "error": str(e)}
    
    async def migrate_agent_mappings(self) -> Dict[str, Any]:
        """迁移智能体映射"""
        try:
            # 创建智能体映射
            mappings = [
                {
                    "id": "mapping_diagnosis",
                    "agent_type": "diagnosis",
                    "allowed_categories": ["diagnosis_knowledge"],
                    "priority_order": ["diagnosis_knowledge"],
                    "search_restrictions": {
                        "chunk_types": ["symptom_description", "troubleshooting_step", "solution"],
                        "max_results": 20,
                        "min_score": 0.7
                    },
                    "description": "诊断智能体只能访问诊断知识库",
                    "is_active": True
                },
                {
                    "id": "mapping_execution",
                    "agent_type": "execution",
                    "allowed_categories": ["execution_knowledge"],
                    "priority_order": ["execution_knowledge"],
                    "search_restrictions": {
                        "chunk_types": ["api_endpoint", "operation_guide"],
                        "max_results": 15,
                        "min_score": 0.8
                    },
                    "description": "执行智能体只能访问执行知识库",
                    "is_active": True
                },
                {
                    "id": "mapping_knowledge",
                    "agent_type": "knowledge",
                    "allowed_categories": ["knowledge_management"],
                    "priority_order": ["knowledge_management"],
                    "search_restrictions": {
                        "chunk_types": ["best_practice", "operation_guide"],
                        "max_results": 25,
                        "min_score": 0.6
                    },
                    "description": "知识智能体只能访问知识管理库",
                    "is_active": True
                },
                {
                    "id": "mapping_analysis",
                    "agent_type": "analysis",
                    "allowed_categories": ["analysis_knowledge"],
                    "priority_order": ["analysis_knowledge"],
                    "search_restrictions": {
                        "chunk_types": ["analysis_method", "best_practice"],
                        "max_results": 30,
                        "min_score": 0.65
                    },
                    "description": "分析智能体只能访问分析知识库",
                    "is_active": True
                },
                {
                    "id": "mapping_classification",
                    "agent_type": "classification",
                    "allowed_categories": ["classification_knowledge"],
                    "priority_order": ["classification_knowledge"],
                    "search_restrictions": {
                        "chunk_types": ["default_chunk"],
                        "max_results": 10,
                        "min_score": 0.75
                    },
                    "description": "分类智能体只能访问分类知识库",
                    "is_active": True
                }
            ]
            
            # 批量索引
            result = await self.es_service.bulk_index(
                index="agent_mappings",
                documents=mappings,
                id_field="id"
            )
            
            self.migration_stats["mappings"] = result["success"]
            return result
            
        except Exception as e:
            logger.error(f"智能体映射迁移失败: {e}")
            self.migration_stats["errors"].append(f"智能体映射迁移错误: {str(e)}")
            return {"success": 0, "error": str(e)}


async def main():
    """主函数"""
    # SQLite数据库路径
    sqlite_db_path = Path(__file__).parent.parent.parent.parent / "knowledge_base.db"
    
    if not sqlite_db_path.exists():
        logger.error(f"SQLite数据库不存在: {sqlite_db_path}")
        print(f"❌ SQLite数据库不存在: {sqlite_db_path}")
        print("请确保knowledge_base.db文件存在于项目根目录")
        return
    
    print("=" * 60)
    print("知识库数据迁移工具")
    print("=" * 60)
    print(f"SQLite数据库: {sqlite_db_path}")
    print(f"目标: Elasticsearch")
    print("=" * 60)
    
    # 创建迁移器
    migrator = DataMigrator(str(sqlite_db_path))
    
    # 执行迁移
    print("\n开始迁移...")
    result = await migrator.migrate_all()
    
    # 输出结果
    print("\n" + "=" * 60)
    print("迁移完成!")
    print("=" * 60)
    print(f"✅ 文档迁移: {result['stats']['documents']}")
    print(f"✅ 分片迁移: {result['stats']['chunks']}")
    print(f"✅ 分类规则: {result['stats']['categories']}")
    print(f"✅ 智能体映射: {result['stats']['mappings']}")
    
    if result['stats']['errors']:
        print(f"\n⚠️  错误信息:")
        for error in result['stats']['errors']:
            print(f"  - {error}")
    
    print("=" * 60)
    
    # 关闭连接
    await migrator.es_service.close()


if __name__ == "__main__":
    asyncio.run(main())
