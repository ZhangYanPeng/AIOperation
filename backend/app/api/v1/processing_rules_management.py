"""
处理规则管理API
管理文档处理规则，用于自动分类建议和分块策略选择
"""
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, desc

from app.models.database import get_session
from app.models.database.knowledge import (
    DocumentProcessingRule,
    AgentType,
    KnowledgeCategory
)
from app.services.knowledge.agent_category_service import get_agent_category_service
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


class ProcessingRuleCreateRequest(BaseModel):
    """处理规则创建请求"""
    rule_name: str = Field(..., min_length=1, max_length=100, description="规则名称")
    document_pattern: Optional[str] = Field(None, max_length=200, description="文档名称模式(正则表达式)")
    content_pattern: Optional[str] = Field(None, max_length=1000, description="内容模式(正则表达式)")
    suggested_category: KnowledgeCategory = Field(..., description="建议分类")
    suggested_agent_type: AgentType = Field(..., description="建议智能体类型")
    chunk_strategy: str = Field("semantic_chunking", description="分块策略")
    chunk_size: int = Field(1000, ge=100, le=5000, description="分块大小")
    chunk_overlap: int = Field(200, ge=0, le=1000, description="分块重叠")
    weight_multiplier: float = Field(1.0, ge=0.1, le=3.0, description="权重倍数")
    rule_priority: int = Field(1, ge=1, le=10, description="规则优先级")


class ProcessingRuleUpdateRequest(BaseModel):
    """处理规则更新请求"""
    rule_name: Optional[str] = Field(None, min_length=1, max_length=100, description="规则名称")
    document_pattern: Optional[str] = Field(None, max_length=200, description="文档名称模式")
    content_pattern: Optional[str] = Field(None, max_length=1000, description="内容模式")
    suggested_category: Optional[KnowledgeCategory] = Field(None, description="建议分类")
    suggested_agent_type: Optional[AgentType] = Field(None, description="建议智能体类型")
    chunk_strategy: Optional[str] = Field(None, description="分块策略")
    chunk_size: Optional[int] = Field(None, ge=100, le=5000, description="分块大小")
    chunk_overlap: Optional[int] = Field(None, ge=0, le=1000, description="分块重叠")
    weight_multiplier: Optional[float] = Field(None, ge=0.1, le=3.0, description="权重倍数")
    rule_priority: Optional[int] = Field(None, ge=1, le=10, description="规则优先级")
    is_active: Optional[bool] = Field(None, description="是否激活")


class RuleTestRequest(BaseModel):
    """规则测试请求"""
    filename: str = Field(..., description="测试文件名")
    content_sample: str = Field(..., max_length=2000, description="测试内容样本")


class ProcessingRuleService:
    """处理规则管理服务"""
    
    def __init__(self):
        self.agent_service = get_agent_category_service()
    
    async def create_processing_rule(
        self,
        rule_data: ProcessingRuleCreateRequest,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """创建处理规则"""
        
        # 验证规则名称唯一性
        stmt = select(DocumentProcessingRule).where(
            DocumentProcessingRule.rule_name == rule_data.rule_name
        )
        result = await db.execute(stmt)
        existing_rule = result.scalar_one_or_none()
        
        if existing_rule:
            raise HTTPException(
                status_code=400,
                detail=f"Processing rule with name '{rule_data.rule_name}' already exists"
            )
        
        # 验证智能体和分类的匹配
        allowed_categories = await self.agent_service.get_allowed_categories(rule_data.suggested_agent_type)
        if rule_data.suggested_category not in allowed_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Agent {rule_data.suggested_agent_type} cannot access category {rule_data.suggested_category}"
            )
        
        # 创建规则
        new_rule = DocumentProcessingRule(
            rule_name=rule_data.rule_name,
            document_pattern=rule_data.document_pattern,
            content_pattern=rule_data.content_pattern,
            suggested_category=rule_data.suggested_category,
            suggested_agent_type=rule_data.suggested_agent_type,
            chunk_strategy=rule_data.chunk_strategy,
            chunk_size=rule_data.chunk_size,
            chunk_overlap=rule_data.chunk_overlap,
            weight_multiplier=rule_data.weight_multiplier,
            rule_priority=rule_data.rule_priority,
            is_active=1
        )
        
        db.add(new_rule)
        await db.commit()
        await db.refresh(new_rule)
        
        logger.info(f"Created processing rule: {rule_data.rule_name}")
        
        return {
            "rule_id": new_rule.id,
            "rule_name": new_rule.rule_name,
            "created_at": new_rule.created_at.isoformat() if new_rule.created_at else None
        }
    
    async def update_processing_rule(
        self,
        rule_id: str,
        rule_data: ProcessingRuleUpdateRequest,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """更新处理规则"""
        
        # 查找规则
        stmt = select(DocumentProcessingRule).where(DocumentProcessingRule.id == rule_id)
        result = await db.execute(stmt)
        rule = result.scalar_one_or_none()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Processing rule not found")
        
        # 更新字段
        update_fields = {}
        if rule_data.rule_name is not None:
            # 检查名称唯一性
            if rule_data.rule_name != rule.rule_name:
                stmt = select(DocumentProcessingRule).where(
                    and_(
                        DocumentProcessingRule.rule_name == rule_data.rule_name,
                        DocumentProcessingRule.id != rule_id
                    )
                )
                result = await db.execute(stmt)
                existing_rule = result.scalar_one_or_none()
                if existing_rule:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Processing rule with name '{rule_data.rule_name}' already exists"
                    )
            update_fields['rule_name'] = rule_data.rule_name
        
        if rule_data.document_pattern is not None:
            update_fields['document_pattern'] = rule_data.document_pattern
        if rule_data.content_pattern is not None:
            update_fields['content_pattern'] = rule_data.content_pattern
        if rule_data.suggested_category is not None:
            update_fields['suggested_category'] = rule_data.suggested_category
        if rule_data.suggested_agent_type is not None:
            update_fields['suggested_agent_type'] = rule_data.suggested_agent_type
        if rule_data.chunk_strategy is not None:
            update_fields['chunk_strategy'] = rule_data.chunk_strategy
        if rule_data.chunk_size is not None:
            update_fields['chunk_size'] = rule_data.chunk_size
        if rule_data.chunk_overlap is not None:
            update_fields['chunk_overlap'] = rule_data.chunk_overlap
        if rule_data.weight_multiplier is not None:
            update_fields['weight_multiplier'] = rule_data.weight_multiplier
        if rule_data.rule_priority is not None:
            update_fields['rule_priority'] = rule_data.rule_priority
        if rule_data.is_active is not None:
            update_fields['is_active'] = 1 if rule_data.is_active else 0
        
        # 验证智能体和分类匹配（如果两者都要更新）
        agent_type = update_fields.get('suggested_agent_type', rule.suggested_agent_type)
        category = update_fields.get('suggested_category', rule.suggested_category)
        
        if agent_type and category:
            allowed_categories = await self.agent_service.get_allowed_categories(agent_type)
            if category not in allowed_categories:
                raise HTTPException(
                    status_code=400,
                    detail=f"Agent {agent_type} cannot access category {category}"
                )
        
        # 应用更新
        for field, value in update_fields.items():
            setattr(rule, field, value)
        
        await db.commit()
        
        logger.info(f"Updated processing rule: {rule.rule_name}")
        
        return {
            "rule_id": rule.id,
            "rule_name": rule.rule_name,
            "updated_fields": list(update_fields.keys()),
            "updated_at": rule.updated_at.isoformat() if rule.updated_at else None
        }
    
    async def delete_processing_rule(self, rule_id: str, db: AsyncSession) -> Dict[str, Any]:
        """删除处理规则"""
        
        stmt = select(DocumentProcessingRule).where(DocumentProcessingRule.id == rule_id)
        result = await db.execute(stmt)
        rule = result.scalar_one_or_none()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Processing rule not found")
        
        rule_name = rule.rule_name
        await db.delete(rule)
        await db.commit()
        
        logger.info(f"Deleted processing rule: {rule_name}")
        
        return {
            "rule_id": rule_id,
            "rule_name": rule_name,
            "deleted_at": "now"
        }
    
    async def get_processing_rules(
        self,
        page: int = 1,
        page_size: int = 20,
        active_only: bool = True,
        agent_type: Optional[AgentType] = None,
        category: Optional[KnowledgeCategory] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """获取处理规则列表"""
        
        offset = (page - 1) * page_size
        
        # 构建查询条件
        conditions = []
        if active_only:
            conditions.append(DocumentProcessingRule.is_active == 1)
        if agent_type:
            conditions.append(DocumentProcessingRule.suggested_agent_type == agent_type)
        if category:
            conditions.append(DocumentProcessingRule.suggested_category == category)
        
        # 查询规则
        stmt = select(DocumentProcessingRule).where(and_(*conditions) if conditions else True)\
                .order_by(desc(DocumentProcessingRule.rule_priority), DocumentProcessingRule.created_at)\
                .offset(offset).limit(page_size)
        
        result = await db.execute(stmt)
        rules = result.scalars().all()
        
        # 查询总数
        count_stmt = select(func.count(DocumentProcessingRule.id))\
                    .where(and_(*conditions) if conditions else True)
        count_result = await db.execute(count_stmt)
        total_count = count_result.scalar() or 0
        
        # 转换为响应格式
        rule_list = []
        for rule in rules:
            rule_list.append({
                "rule_id": rule.id,
                "rule_name": rule.rule_name,
                "document_pattern": rule.document_pattern,
                "content_pattern": rule.content_pattern,
                "suggested_category": rule.suggested_category.value if rule.suggested_category else None,
                "suggested_agent_type": rule.suggested_agent_type.value if rule.suggested_agent_type else None,
                "chunk_strategy": rule.chunk_strategy,
                "chunk_size": rule.chunk_size,
                "chunk_overlap": rule.chunk_overlap,
                "weight_multiplier": rule.weight_multiplier,
                "rule_priority": rule.rule_priority,
                "is_active": rule.is_active == 1,
                "created_at": rule.created_at.isoformat() if rule.created_at else None,
                "updated_at": rule.updated_at.isoformat() if rule.updated_at else None
            })
        
        return {
            "rules": rule_list,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_count": total_count,
                "total_pages": (total_count + page_size - 1) // page_size
            },
            "filters": {
                "active_only": active_only,
                "agent_type": agent_type.value if agent_type else None,
                "category": category.value if category else None
            }
        }
    
    async def test_processing_rule(
        self,
        rule_id: str,
        filename: str,
        content_sample: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """测试处理规则"""
        
        # 获取规则
        stmt = select(DocumentProcessingRule).where(DocumentProcessingRule.id == rule_id)
        result = await db.execute(stmt)
        rule = result.scalar_one_or_none()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Processing rule not found")
        
        # 测试匹配
        import re
        
        document_match = False
        content_match = False
        
        try:
            # 测试文档名称模式
            if rule.document_pattern:
                document_match = bool(re.search(rule.document_pattern, filename, re.IGNORECASE))
            
            # 测试内容模式
            if rule.content_pattern:
                content_match = bool(re.search(rule.content_pattern, content_sample, re.IGNORECASE | re.MULTILINE))
            
            # 规则匹配逻辑：文档模式或内容模式匹配即可
            rule_matches = (rule.document_pattern and document_match) or (rule.content_pattern and content_match)
            
        except re.error as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid regex pattern in rule: {str(e)}"
            )
        
        return {
            "rule_id": rule.id,
            "rule_name": rule.rule_name,
            "test_input": {
                "filename": filename,
                "content_sample": content_sample[:100] + "..." if len(content_sample) > 100 else content_sample
            },
            "match_results": {
                "document_pattern_match": document_match if rule.document_pattern else None,
                "content_pattern_match": content_match if rule.content_pattern else None,
                "overall_match": rule_matches
            },
            "rule_config": {
                "document_pattern": rule.document_pattern,
                "content_pattern": rule.content_pattern,
                "suggested_category": rule.suggested_category.value if rule.suggested_category else None,
                "suggested_agent_type": rule.suggested_agent_type.value if rule.suggested_agent_type else None
            }
        }


# 全局服务实例
_rule_service: Optional[ProcessingRuleService] = None


def get_rule_service() -> ProcessingRuleService:
    """获取规则服务实例"""
    global _rule_service
    if _rule_service is None:
        _rule_service = ProcessingRuleService()
    return _rule_service


# API路由定义

@router.post("/processing-rules")
async def create_processing_rule(
    request: ProcessingRuleCreateRequest,
    service: ProcessingRuleService = Depends(get_rule_service),
    db: AsyncSession = Depends(get_session)
):
    """创建处理规则"""
    try:
        result = await service.create_processing_rule(request, db)
        
        return {
            "code": 200,
            "message": "Processing rule created successfully",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create processing rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/processing-rules/{rule_id}")
async def update_processing_rule(
    rule_id: str,
    request: ProcessingRuleUpdateRequest,
    service: ProcessingRuleService = Depends(get_rule_service),
    db: AsyncSession = Depends(get_session)
):
    """更新处理规则"""
    try:
        result = await service.update_processing_rule(rule_id, request, db)
        
        return {
            "code": 200,
            "message": "Processing rule updated successfully",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update processing rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/processing-rules/{rule_id}")
async def delete_processing_rule(
    rule_id: str,
    service: ProcessingRuleService = Depends(get_rule_service),
    db: AsyncSession = Depends(get_session)
):
    """删除处理规则"""
    try:
        result = await service.delete_processing_rule(rule_id, db)
        
        return {
            "code": 200,
            "message": "Processing rule deleted successfully",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete processing rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/processing-rules")
async def get_processing_rules(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小"),
    active_only: bool = Query(True, description="仅显示激活的规则"),
    agent_type: Optional[AgentType] = Query(None, description="智能体类型过滤"),
    category: Optional[KnowledgeCategory] = Query(None, description="分类过滤"),
    service: ProcessingRuleService = Depends(get_rule_service),
    db: AsyncSession = Depends(get_session)
):
    """获取处理规则列表"""
    try:
        result = await service.get_processing_rules(
            page=page,
            page_size=page_size,
            active_only=active_only,
            agent_type=agent_type,
            category=category,
            db=db
        )
        
        return {
            "code": 200,
            "message": "Processing rules retrieved successfully",
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to get processing rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/processing-rules/{rule_id}")
async def get_processing_rule(
    rule_id: str,
    db: AsyncSession = Depends(get_session)
):
    """获取单个处理规则详情"""
    try:
        stmt = select(DocumentProcessingRule).where(DocumentProcessingRule.id == rule_id)
        result = await db.execute(stmt)
        rule = result.scalar_one_or_none()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Processing rule not found")
        
        rule_data = {
            "rule_id": rule.id,
            "rule_name": rule.rule_name,
            "document_pattern": rule.document_pattern,
            "content_pattern": rule.content_pattern,
            "suggested_category": rule.suggested_category.value if rule.suggested_category else None,
            "suggested_agent_type": rule.suggested_agent_type.value if rule.suggested_agent_type else None,
            "chunk_strategy": rule.chunk_strategy,
            "chunk_size": rule.chunk_size,
            "chunk_overlap": rule.chunk_overlap,
            "weight_multiplier": rule.weight_multiplier,
            "rule_priority": rule.rule_priority,
            "is_active": rule.is_active == 1,
            "created_at": rule.created_at.isoformat() if rule.created_at else None,
            "updated_at": rule.updated_at.isoformat() if rule.updated_at else None
        }
        
        return {
            "code": 200,
            "message": "Processing rule retrieved successfully",
            "data": rule_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get processing rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/processing-rules/{rule_id}/test")
async def test_processing_rule(
    rule_id: str,
    request: RuleTestRequest,
    service: ProcessingRuleService = Depends(get_rule_service),
    db: AsyncSession = Depends(get_session)
):
    """测试处理规则"""
    try:
        result = await service.test_processing_rule(
            rule_id=rule_id,
            filename=request.filename,
            content_sample=request.content_sample,
            db=db
        )
        
        return {
            "code": 200,
            "message": "Rule test completed",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to test processing rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/processing-rules/statistics")
async def get_processing_rules_statistics(
    db: AsyncSession = Depends(get_session)
):
    """获取处理规则统计信息"""
    try:
        # 总规则数
        total_stmt = select(func.count(DocumentProcessingRule.id))
        total_result = await db.execute(total_stmt)
        total_rules = total_result.scalar() or 0
        
        # 激活规则数
        active_stmt = select(func.count(DocumentProcessingRule.id))\
                     .where(DocumentProcessingRule.is_active == 1)
        active_result = await db.execute(active_stmt)
        active_rules = active_result.scalar() or 0
        
        # 按分类统计
        category_stats = {}
        for category in KnowledgeCategory:
            stmt = select(func.count(DocumentProcessingRule.id))\
                  .where(DocumentProcessingRule.suggested_category == category)
            result = await db.execute(stmt)
            count = result.scalar() or 0
            category_stats[category.value] = count
        
        # 按智能体类型统计
        agent_stats = {}
        for agent_type in AgentType:
            stmt = select(func.count(DocumentProcessingRule.id))\
                  .where(DocumentProcessingRule.suggested_agent_type == agent_type)
            result = await db.execute(stmt)
            count = result.scalar() or 0
            agent_stats[agent_type.value] = count
        
        return {
            "code": 200,
            "message": "Processing rules statistics retrieved",
            "data": {
                "total_rules": total_rules,
                "active_rules": active_rules,
                "inactive_rules": total_rules - active_rules,
                "category_distribution": category_stats,
                "agent_type_distribution": agent_stats
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get processing rules statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))