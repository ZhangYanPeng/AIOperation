"""
问题分类API
提供问题分类和路由服务
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from agents.classification_agent import ClassificationAgent, IntentAnalysisModule
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()

# 全局分类智能体实例
_classification_agent: Optional[ClassificationAgent] = None


def get_classification_agent() -> ClassificationAgent:
    """获取分类智能体实例"""
    global _classification_agent
    if _classification_agent is None:
        _classification_agent = ClassificationAgent()
    return _classification_agent


# 请求/响应模型
class ClassificationRequest(BaseModel):
    """分类请求"""
    problem_description: str = Field(..., description="问题描述")
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文信息")
    session_id: Optional[str] = Field(default=None, description="会话ID")


class ClassificationResponse(BaseModel):
    """分类响应"""
    diagnosis_type: str = Field(..., description="诊断类型")
    target_category: str = Field(..., description="目标知识库分类")
    parameters: Dict[str, Any] = Field(..., description="提取的参数")
    confidence: float = Field(..., description="分类置信度")
    reasoning: str = Field(..., description="分类理由")
    suggested_agent: str = Field(..., description="建议的目标智能体")
    timestamp: str = Field(..., description="分类时间戳")


class RoutingRequest(BaseModel):
    """路由请求"""
    classification_result: Dict[str, Any] = Field(..., description="分类结果")


class RoutingResponse(BaseModel):
    """路由响应"""
    target_agent: str = Field(..., description="目标智能体")
    knowledge_category: str = Field(..., description="知识库分类")
    search_parameters: Dict[str, Any] = Field(..., description="搜索参数")
    routing_priority: int = Field(..., description="路由优先级")


class RuleRequest(BaseModel):
    """分类规则请求"""
    rule_name: str = Field(..., description="规则名称")
    pattern: str = Field(..., description="匹配模式")
    diagnosis_type: str = Field(..., description="诊断类型")
    priority: int = Field(default=1, description="优先级")
    parameters_template: Dict[str, Any] = Field(default={}, description="参数模板")
    confidence_threshold: float = Field(default=0.8, description="置信度阈值")
    examples: Optional[str] = Field(default=None, description="示例")
    is_active: bool = Field(default=True, description="是否激活")


@router.post("/analyze", response_model=ClassificationResponse)
async def analyze_problem(
    request: ClassificationRequest,
    agent: ClassificationAgent = Depends(get_classification_agent)
):
    """
    分析问题并进行分类
    
    - **problem_description**: 用户问题描述
    - **context**: 可选的上下文信息
    - **session_id**: 可选的会话ID
    """
    try:
        logger.info(
            "收到分类请求",
            problem_description=request.problem_description[:50],
            session_id=request.session_id
        )
        
        # 执行分类
        classification_result = await agent.intent_analyzer.analyze_intent(
            request.problem_description
        )
        
        # 构建响应
        response = ClassificationResponse(
            diagnosis_type=classification_result.diagnosis_type,
            target_category=classification_result.target_category,
            parameters=classification_result.parameters,
            confidence=classification_result.confidence,
            reasoning=classification_result.reasoning,
            suggested_agent=classification_result.suggested_agent,
            timestamp=datetime.now().isoformat()
        )
        
        logger.info(
            "分类完成",
            diagnosis_type=response.diagnosis_type,
            confidence=response.confidence
        )
        
        return response
        
    except Exception as e:
        logger.error(f"分类失败: {e}")
        raise HTTPException(status_code=500, detail=f"分类失败: {str(e)}")


@router.post("/route", response_model=RoutingResponse)
async def route_to_agent(
    request: RoutingRequest,
    agent: ClassificationAgent = Depends(get_classification_agent)
):
    """
    根据分类结果生成路由信息
    
    - **classification_result**: 分类结果
    """
    try:
        # 创建分类结果对象
        from agents.classification_agent import ClassificationResult
        
        classification_result = ClassificationResult(
            diagnosis_type=request.classification_result.get("diagnosis_type", ""),
            target_category=request.classification_result.get("target_category", ""),
            parameters=request.classification_result.get("parameters", {}),
            confidence=request.classification_result.get("confidence", 0.0),
            reasoning=request.classification_result.get("reasoning", ""),
            suggested_agent=request.classification_result.get("suggested_agent", "")
        )
        
        # 生成路由信息
        routing_info = agent.route_to_knowledge_base(classification_result)
        
        # 构建响应
        response = RoutingResponse(
            target_agent=routing_info.target_agent,
            knowledge_category=routing_info.knowledge_category,
            search_parameters=routing_info.search_parameters,
            routing_priority=routing_info.routing_priority
        )
        
        return response
        
    except Exception as e:
        logger.error(f"路由生成失败: {e}")
        raise HTTPException(status_code=500, detail=f"路由生成失败: {str(e)}")


@router.get("/rules")
async def get_classification_rules():
    """
    获取所有分类规则
    """
    try:
        # TODO: 从Elasticsearch加载分类规则
        rules = [
            {
                "rule_name": "website_access_classification",
                "diagnosis_type": "website_access",
                "priority": 1,
                "is_active": True
            },
            {
                "rule_name": "network_connectivity_classification",
                "diagnosis_type": "network_connectivity",
                "priority": 2,
                "is_active": True
            },
            {
                "rule_name": "service_health_classification",
                "diagnosis_type": "service_health",
                "priority": 3,
                "is_active": True
            }
        ]
        
        return {
            "code": 200,
            "message": "获取分类规则成功",
            "data": {
                "rules": rules,
                "total": len(rules)
            }
        }
        
    except Exception as e:
        logger.error(f"获取分类规则失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取分类规则失败: {str(e)}")


@router.post("/rules")
async def create_classification_rule(request: RuleRequest):
    """
    创建新的分类规则
    """
    try:
        # TODO: 保存到Elasticsearch
        logger.info(f"创建分类规则: {request.rule_name}")
        
        return {
            "code": 200,
            "message": "分类规则创建成功",
            "data": {
                "rule_name": request.rule_name,
                "diagnosis_type": request.diagnosis_type,
                "created_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"创建分类规则失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建分类规则失败: {str(e)}")


@router.put("/rules/{rule_name}")
async def update_classification_rule(rule_name: str, request: RuleRequest):
    """
    更新分类规则
    """
    try:
        # TODO: 更新Elasticsearch中的规则
        logger.info(f"更新分类规则: {rule_name}")
        
        return {
            "code": 200,
            "message": "分类规则更新成功",
            "data": {
                "rule_name": rule_name,
                "updated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"更新分类规则失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新分类规则失败: {str(e)}")


@router.delete("/rules/{rule_name}")
async def delete_classification_rule(rule_name: str):
    """
    删除分类规则
    """
    try:
        # TODO: 从Elasticsearch删除规则
        logger.info(f"删除分类规则: {rule_name}")
        
        return {
            "code": 200,
            "message": "分类规则删除成功",
            "data": {
                "rule_name": rule_name,
                "deleted_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"删除分类规则失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除分类规则失败: {str(e)}")


@router.get("/types")
async def get_diagnosis_types():
    """
    获取所有支持的诊断类型
    """
    types = [
        {
            "type": "website_access",
            "name": "网站访问故障诊断",
            "description": "用户无法访问特定网站或网页",
            "required_parameters": ["domain"]
        },
        {
            "type": "network_connectivity",
            "name": "网络连通性诊断",
            "description": "检查与特定IP地址或主机的网络连通性",
            "required_parameters": ["target"]
        },
        {
            "type": "service_health",
            "name": "服务健康检查",
            "description": "检查特定服务或端口的可用性",
            "required_parameters": ["service_name"]
        },
        {
            "type": "general_diagnosis",
            "name": "通用诊断",
            "description": "问题描述不明确，需要进一步澄清",
            "required_parameters": []
        }
    ]
    
    return {
        "code": 200,
        "message": "获取诊断类型成功",
        "data": {
            "types": types,
            "total": len(types)
        }
    }


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "code": 200,
        "message": "分类服务运行正常",
        "data": {
            "service": "classification",
            "status": "healthy",
            "timestamp": datetime.now().isoformat()
        }
    }
