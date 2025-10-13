"""
智能体分类映射服务
管理智能体与知识库分类的映射关系，实现分类限制检索
"""
from typing import Dict, List, Any, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.models.database.knowledge import (
    AgentCategoryMapping, 
    AgentType, 
    KnowledgeCategory,
    DocumentProcessingRule,
    KnowledgeSearchLog
)
from app.models.database import get_session
from app.core.logging import get_logger
from datetime import datetime
import json

logger = get_logger(__name__)


class AgentCategoryService:
    """智能体分类映射服务"""
    
    def __init__(self):
        self._cache = {}
        self._cache_expires = {}
        self.cache_duration = 300  # 5分钟缓存
        
        # 默认的智能体分类映射关系
        self.default_mappings = {
            AgentType.DIAGNOSIS: {
                "allowed_categories": [KnowledgeCategory.DIAGNOSIS_KNOWLEDGE],
                "priority_order": [KnowledgeCategory.DIAGNOSIS_KNOWLEDGE],
                "search_restrictions": {
                    "chunk_types": ["symptom_description", "troubleshooting_step", "solution"],
                    "max_results": 20,
                    "min_score": 0.7
                },
                "description": "诊断智能体只能访问诊断知识库，专注于故障分析和问题排查"
            },
            AgentType.EXECUTION: {
                "allowed_categories": [KnowledgeCategory.EXECUTION_KNOWLEDGE],
                "priority_order": [KnowledgeCategory.EXECUTION_KNOWLEDGE],
                "search_restrictions": {
                    "chunk_types": ["api_endpoint", "operation_guide"],
                    "max_results": 15,
                    "min_score": 0.8
                },
                "description": "执行智能体只能访问执行知识库，专注于API调用和操作执行"
            },
            AgentType.KNOWLEDGE: {
                "allowed_categories": [KnowledgeCategory.KNOWLEDGE_MANAGEMENT],
                "priority_order": [KnowledgeCategory.KNOWLEDGE_MANAGEMENT],
                "search_restrictions": {
                    "chunk_types": ["best_practice", "operation_guide"],
                    "max_results": 25,
                    "min_score": 0.6
                },
                "description": "知识智能体只能访问知识管理库，专注于上下文管理和知识检索"
            },
            AgentType.ANALYSIS: {
                "allowed_categories": [KnowledgeCategory.ANALYSIS_KNOWLEDGE],
                "priority_order": [KnowledgeCategory.ANALYSIS_KNOWLEDGE],
                "search_restrictions": {
                    "chunk_types": ["analysis_method", "best_practice"],
                    "max_results": 30,
                    "min_score": 0.65
                },
                "description": "分析智能体只能访问分析知识库，专注于数据分析和性能监控"
            },
            AgentType.CLASSIFICATION: {
                "allowed_categories": [KnowledgeCategory.CLASSIFICATION_KNOWLEDGE],
                "priority_order": [KnowledgeCategory.CLASSIFICATION_KNOWLEDGE],
                "search_restrictions": {
                    "chunk_types": ["default_chunk"],
                    "max_results": 10,
                    "min_score": 0.75
                },
                "description": "分类智能体只能访问分类知识库，专注于问题分类和意图识别"
            }
        }
    
    async def initialize_default_mappings(self) -> bool:
        """初始化默认的智能体分类映射"""
        try:
            async with get_session() as db:
                for agent_type, mapping_data in self.default_mappings.items():
                    # 检查映射是否已存在
                    stmt = select(AgentCategoryMapping).where(
                        AgentCategoryMapping.agent_type == agent_type
                    )
                    existing = await db.execute(stmt)
                    existing_mapping = existing.scalar_one_or_none()
                    
                    if not existing_mapping:
                        # 创建新映射
                        new_mapping = AgentCategoryMapping(
                            agent_type=agent_type,
                            allowed_categories=mapping_data["allowed_categories"],
                            priority_order=mapping_data["priority_order"],
                            search_restrictions=mapping_data["search_restrictions"],
                            description=mapping_data["description"],
                            is_active=1
                        )
                        db.add(new_mapping)
                        logger.info(f"Created default mapping for agent: {agent_type}")
                
                await db.commit()
                return True
                
        except Exception as e:
            logger.error(f"Failed to initialize default mappings: {e}")
            return False
    
    async def get_allowed_categories(self, agent_type: AgentType) -> List[KnowledgeCategory]:
        """获取智能体允许访问的知识库分类"""
        try:
            # 先检查缓存
            cache_key = f"categories_{agent_type}"
            if cache_key in self._cache:
                cache_time = self._cache_expires.get(cache_key, 0)
                if (datetime.now().timestamp() - cache_time) < self.cache_duration:
                    return self._cache[cache_key]
            
            async with get_session() as db:
                stmt = select(AgentCategoryMapping).where(
                    and_(
                        AgentCategoryMapping.agent_type == agent_type,
                        AgentCategoryMapping.is_active == 1
                    )
                )
                result = await db.execute(stmt)
                mapping = result.scalar_one_or_none()
                
                if mapping:
                    categories = [KnowledgeCategory(cat) for cat in mapping.allowed_categories]
                else:
                    # 返回默认映射
                    categories = self.default_mappings.get(agent_type, {}).get("allowed_categories", [])
                
                # 更新缓存
                self._cache[cache_key] = categories
                self._cache_expires[cache_key] = datetime.now().timestamp()
                
                return categories
                
        except Exception as e:
            logger.error(f"Failed to get allowed categories for {agent_type}: {e}")
            # 返回默认映射
            return self.default_mappings.get(agent_type, {}).get("allowed_categories", [])
    
    async def get_search_restrictions(self, agent_type: AgentType) -> Dict[str, Any]:
        """获取智能体的搜索限制条件"""
        try:
            async with get_session() as db:
                stmt = select(AgentCategoryMapping).where(
                    and_(
                        AgentCategoryMapping.agent_type == agent_type,
                        AgentCategoryMapping.is_active == 1
                    )
                )
                result = await db.execute(stmt)
                mapping = result.scalar_one_or_none()
                
                if mapping and mapping.search_restrictions:
                    return mapping.search_restrictions
                else:
                    return self.default_mappings.get(agent_type, {}).get("search_restrictions", {})
                    
        except Exception as e:
            logger.error(f"Failed to get search restrictions for {agent_type}: {e}")
            return self.default_mappings.get(agent_type, {}).get("search_restrictions", {})
    
    async def validate_search_request(
        self, 
        agent_type: AgentType, 
        query: str,
        category_filter: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """验证搜索请求是否符合智能体的访问限制"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "filtered_categories": [],
            "restrictions": {}
        }
        
        try:
            # 获取允许的分类
            allowed_categories = await self.get_allowed_categories(agent_type)
            allowed_category_strs = [cat.value for cat in allowed_categories]
            
            # 检查分类过滤条件
            if category_filter:
                # 验证请求的分类是否在允许范围内
                invalid_categories = set(category_filter) - set(allowed_category_strs)
                if invalid_categories:
                    validation_result["valid"] = False
                    validation_result["errors"].append(
                        f"Agent {agent_type} is not allowed to access categories: {list(invalid_categories)}"
                    )
                
                # 过滤出有效的分类
                valid_categories = set(category_filter) & set(allowed_category_strs)
                validation_result["filtered_categories"] = list(valid_categories)
            else:
                # 如果没有指定分类过滤，使用所有允许的分类
                validation_result["filtered_categories"] = allowed_category_strs
            
            # 获取搜索限制
            restrictions = await self.get_search_restrictions(agent_type)
            validation_result["restrictions"] = restrictions
            
            # 检查查询长度
            if len(query) < 3:
                validation_result["warnings"].append("Query is too short, may not return good results")
            elif len(query) > 500:
                validation_result["warnings"].append("Query is very long, consider shortening it")
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Failed to validate search request: {e}")
            validation_result["valid"] = False
            validation_result["errors"].append(f"Validation error: {str(e)}")
            return validation_result
    
    async def log_search_request(
        self,
        session_id: Optional[str],
        agent_type: AgentType,
        query: str,
        category_filter: Optional[List[str]],
        results_count: int,
        search_time_ms: int,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> bool:
        """记录搜索请求日志"""
        try:
            async with get_session() as db:
                search_log = KnowledgeSearchLog(
                    session_id=session_id,
                    agent_type=agent_type,
                    query=query,
                    category_filter=category_filter,
                    results_count=results_count,
                    search_time_ms=search_time_ms,
                    success=1 if success else 0,
                    error_message=error_message
                )
                db.add(search_log)
                await db.commit()
                return True
                
        except Exception as e:
            logger.error(f"Failed to log search request: {e}")
            return False
    
    async def get_processing_rule(self, filename: str, content_sample: str = "") -> Optional[Dict[str, Any]]:
        """根据文件名和内容获取处理规则"""
        try:
            async with get_session() as db:
                stmt = select(DocumentProcessingRule).where(
                    DocumentProcessingRule.is_active == 1
                ).order_by(DocumentProcessingRule.rule_priority.desc())
                
                result = await db.execute(stmt)
                rules = result.scalars().all()
                
                for rule in rules:
                    # 检查文件名模式
                    if rule.document_pattern:
                        import re
                        if re.search(rule.document_pattern, filename, re.IGNORECASE):
                            return {
                                "rule_name": rule.rule_name,
                                "suggested_category": rule.suggested_category,
                                "suggested_agent_type": rule.suggested_agent_type,
                                "chunk_strategy": rule.chunk_strategy,
                                "chunk_size": rule.chunk_size,
                                "chunk_overlap": rule.chunk_overlap,
                                "weight_multiplier": rule.weight_multiplier
                            }
                    
                    # 检查内容模式
                    if rule.content_pattern and content_sample:
                        import re
                        if re.search(rule.content_pattern, content_sample, re.IGNORECASE | re.MULTILINE):
                            return {
                                "rule_name": rule.rule_name,
                                "suggested_category": rule.suggested_category,
                                "suggested_agent_type": rule.suggested_agent_type,
                                "chunk_strategy": rule.chunk_strategy,
                                "chunk_size": rule.chunk_size,
                                "chunk_overlap": rule.chunk_overlap,
                                "weight_multiplier": rule.weight_multiplier
                            }
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get processing rule: {e}")
            return None
    
    async def create_processing_rule(
        self,
        rule_name: str,
        document_pattern: Optional[str] = None,
        content_pattern: Optional[str] = None,
        suggested_category: Optional[KnowledgeCategory] = None,
        suggested_agent_type: Optional[AgentType] = None,
        chunk_strategy: str = "semantic_chunking",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        weight_multiplier: float = 1.0,
        rule_priority: int = 1
    ) -> Optional[str]:
        """创建文档处理规则"""
        try:
            async with get_session() as db:
                new_rule = DocumentProcessingRule(
                    rule_name=rule_name,
                    document_pattern=document_pattern,
                    content_pattern=content_pattern,
                    suggested_category=suggested_category,
                    suggested_agent_type=suggested_agent_type,
                    chunk_strategy=chunk_strategy,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    weight_multiplier=weight_multiplier,
                    rule_priority=rule_priority,
                    is_active=1
                )
                db.add(new_rule)
                await db.commit()
                
                logger.info(f"Created processing rule: {rule_name}")
                return new_rule.id
                
        except Exception as e:
            logger.error(f"Failed to create processing rule: {e}")
            return None
    
    async def update_mapping(
        self,
        agent_type: AgentType,
        allowed_categories: List[KnowledgeCategory],
        priority_order: Optional[List[KnowledgeCategory]] = None,
        search_restrictions: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None
    ) -> bool:
        """更新智能体分类映射"""
        try:
            async with get_session() as db:
                stmt = select(AgentCategoryMapping).where(
                    AgentCategoryMapping.agent_type == agent_type
                )
                result = await db.execute(stmt)
                mapping = result.scalar_one_or_none()
                
                if mapping:
                    # 更新现有映射
                    mapping.allowed_categories = [cat.value for cat in allowed_categories]
                    if priority_order:
                        mapping.priority_order = [cat.value for cat in priority_order]
                    if search_restrictions:
                        mapping.search_restrictions = search_restrictions
                    if description:
                        mapping.description = description
                else:
                    # 创建新映射
                    mapping = AgentCategoryMapping(
                        agent_type=agent_type,
                        allowed_categories=[cat.value for cat in allowed_categories],
                        priority_order=[cat.value for cat in priority_order] if priority_order else None,
                        search_restrictions=search_restrictions,
                        description=description,
                        is_active=1
                    )
                    db.add(mapping)
                
                await db.commit()
                
                # 清除缓存
                cache_key = f"categories_{agent_type}"
                if cache_key in self._cache:
                    del self._cache[cache_key]
                    del self._cache_expires[cache_key]
                
                logger.info(f"Updated mapping for agent: {agent_type}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update mapping: {e}")
            return False
    
    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()
        self._cache_expires.clear()
        logger.info("Agent category service cache cleared")


# 全局服务实例
_agent_category_service: Optional[AgentCategoryService] = None


def get_agent_category_service() -> AgentCategoryService:
    """获取智能体分类服务实例"""
    global _agent_category_service
    if _agent_category_service is None:
        _agent_category_service = AgentCategoryService()
    return _agent_category_service