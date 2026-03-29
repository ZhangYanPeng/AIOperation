"""
智能体管理API接口

提供智能体的完整生命周期管理功能，包括：
1. 智能体注册和配置
2. 智能体状态管理
3. 智能体协作监控
4. 智能体性能统计
5. 智能体版本管理
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Path
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import logging
import asyncio
from enum import Enum

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/api/v1/agents", tags=["agent-management"])


class AgentType(str, Enum):
    """智能体类型枚举"""
    DIAGNOSIS = "diagnosis"
    KNOWLEDGE = "knowledge"
    EXECUTION = "execution"
    ANALYSIS = "analysis"


class AgentStatus(str, Enum):
    """智能体状态枚举"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class CollaborationType(str, Enum):
    """协作类型枚举"""
    REQUEST = "request"
    RESPONSE = "response"
    DELEGATION = "delegation"
    NOTIFICATION = "notification"


# Pydantic模型定义
class AgentCapability(BaseModel):
    """智能体能力定义"""
    capability_id: str
    name: str
    description: str
    version: str
    parameters: Dict[str, Any] = {}


class AgentConfiguration(BaseModel):
    """智能体配置"""
    max_concurrent_tasks: int = Field(default=5, ge=1, le=100)
    timeout_seconds: int = Field(default=300, ge=30, le=3600)
    retry_attempts: int = Field(default=3, ge=0, le=10)
    priority_weight: float = Field(default=1.0, ge=0.1, le=10.0)
    enable_collaboration: bool = True
    collaboration_timeout: int = Field(default=30, ge=5, le=300)
    custom_settings: Dict[str, Any] = {}


class AgentCreateRequest(BaseModel):
    """创建智能体请求"""
    agent_type: AgentType
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    capabilities: List[AgentCapability] = []
    configuration: AgentConfiguration = AgentConfiguration()
    version: str = Field(default="1.0.0", regex=r"^\d+\.\d+\.\d+$")
    tags: List[str] = []


class AgentUpdateRequest(BaseModel):
    """更新智能体请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    status: Optional[AgentStatus] = None
    capabilities: Optional[List[AgentCapability]] = None
    configuration: Optional[AgentConfiguration] = None
    tags: Optional[List[str]] = None


class AgentResponse(BaseModel):
    """智能体响应"""
    id: str
    agent_type: AgentType
    name: str
    description: Optional[str]
    status: AgentStatus
    capabilities: List[AgentCapability]
    configuration: AgentConfiguration
    version: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime
    created_by: str
    metadata: Dict[str, Any] = {}


class CollaborationRecord(BaseModel):
    """协作记录"""
    id: str
    session_id: str
    agent_id: str
    partner_agent_id: str
    collaboration_type: CollaborationType
    message_content: Dict[str, Any]
    priority: int
    status: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_ms: Optional[int]
    result: Optional[Dict[str, Any]]


class AgentStats(BaseModel):
    """智能体统计信息"""
    agent_id: str
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    success_rate: float
    avg_response_time_ms: float
    collaboration_count: int
    last_activity: Optional[datetime]
    uptime_percentage: float


class AgentPerformanceMetrics(BaseModel):
    """智能体性能指标"""
    agent_id: str
    period_start: datetime
    period_end: datetime
    metrics: Dict[str, float]
    trends: Dict[str, str]
    alerts: List[Dict[str, Any]]


# 模拟的智能体存储和管理服务
class AgentManagementService:
    """智能体管理服务"""
    
    def __init__(self):
        self.agents = {}  # agent_id -> agent_data
        self.collaborations = {}  # collaboration_id -> collaboration_data
        self.performance_data = {}  # agent_id -> performance_metrics
        
    async def create_agent(self, agent_data: AgentCreateRequest, created_by: str) -> str:
        """创建智能体"""
        agent_id = f"agent_{agent_data.agent_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        agent = {
            "id": agent_id,
            "agent_type": agent_data.agent_type.value,
            "name": agent_data.name,
            "description": agent_data.description,
            "status": AgentStatus.ACTIVE.value,
            "capabilities": [cap.dict() for cap in agent_data.capabilities],
            "configuration": agent_data.configuration.dict(),
            "version": agent_data.version,
            "tags": agent_data.tags,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "created_by": created_by,
            "metadata": {
                "startup_time": datetime.now().isoformat(),
                "task_count": 0,
                "collaboration_count": 0
            }
        }
        
        self.agents[agent_id] = agent
        
        # 初始化性能数据
        self.performance_data[agent_id] = {
            "total_tasks": 0,
            "completed_tasks": 0,
            "failed_tasks": 0,
            "total_response_time_ms": 0,
            "collaboration_count": 0,
            "last_activity": datetime.now(),
            "startup_time": datetime.now()
        }
        
        logger.info(f"创建智能体: {agent_id} ({agent_data.name})")
        return agent_id
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """获取智能体信息"""
        return self.agents.get(agent_id)
    
    async def update_agent(self, agent_id: str, update_data: AgentUpdateRequest) -> bool:
        """更新智能体"""
        if agent_id not in self.agents:
            return False
        
        agent = self.agents[agent_id]
        
        # 更新字段
        if update_data.name is not None:
            agent["name"] = update_data.name
        if update_data.description is not None:
            agent["description"] = update_data.description
        if update_data.status is not None:
            agent["status"] = update_data.status.value
        if update_data.capabilities is not None:
            agent["capabilities"] = [cap.dict() for cap in update_data.capabilities]
        if update_data.configuration is not None:
            agent["configuration"] = update_data.configuration.dict()
        if update_data.tags is not None:
            agent["tags"] = update_data.tags
        
        agent["updated_at"] = datetime.now()
        
        logger.info(f"更新智能体: {agent_id}")
        return True
    
    async def delete_agent(self, agent_id: str) -> bool:
        """删除智能体"""
        if agent_id not in self.agents:
            return False
        
        # 检查是否有活跃的协作
        active_collaborations = [
            collab for collab in self.collaborations.values()
            if (collab["agent_id"] == agent_id or collab["partner_agent_id"] == agent_id)
            and collab["status"] in ["pending", "processing"]
        ]
        
        if active_collaborations:
            raise HTTPException(
                status_code=400,
                detail=f"无法删除智能体，存在{len(active_collaborations)}个活跃协作"
            )
        
        del self.agents[agent_id]
        if agent_id in self.performance_data:
            del self.performance_data[agent_id]
        
        logger.info(f"删除智能体: {agent_id}")
        return True
    
    async def list_agents(self, 
                         agent_type: Optional[AgentType] = None,
                         status: Optional[AgentStatus] = None,
                         tags: Optional[List[str]] = None,
                         limit: int = 100,
                         offset: int = 0) -> List[Dict[str, Any]]:
        """列出智能体"""
        agents = list(self.agents.values())
        
        # 应用过滤条件
        if agent_type:
            agents = [a for a in agents if a["agent_type"] == agent_type.value]
        if status:
            agents = [a for a in agents if a["status"] == status.value]
        if tags:
            agents = [a for a in agents if any(tag in a["tags"] for tag in tags)]
        
        # 排序
        agents.sort(key=lambda x: x["created_at"], reverse=True)
        
        # 分页
        return agents[offset:offset + limit]
    
    async def get_agent_stats(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """获取智能体统计信息"""
        if agent_id not in self.agents or agent_id not in self.performance_data:
            return None
        
        perf_data = self.performance_data[agent_id]
        agent = self.agents[agent_id]
        
        # 计算成功率
        total_tasks = perf_data["total_tasks"]
        success_rate = (perf_data["completed_tasks"] / total_tasks * 100) if total_tasks > 0 else 100.0
        
        # 计算平均响应时间
        avg_response_time = (perf_data["total_response_time_ms"] / perf_data["completed_tasks"]) if perf_data["completed_tasks"] > 0 else 0.0
        
        # 计算运行时间百分比
        uptime_hours = (datetime.now() - perf_data["startup_time"]).total_seconds() / 3600
        uptime_percentage = 95.0 if agent["status"] == "active" else 0.0  # 简化计算
        
        return {
            "agent_id": agent_id,
            "total_tasks": total_tasks,
            "completed_tasks": perf_data["completed_tasks"],
            "failed_tasks": perf_data["failed_tasks"],
            "success_rate": success_rate,
            "avg_response_time_ms": avg_response_time,
            "collaboration_count": perf_data["collaboration_count"],
            "last_activity": perf_data["last_activity"],
            "uptime_percentage": uptime_percentage
        }
    
    async def record_collaboration(self, collaboration_data: Dict[str, Any]) -> str:
        """记录协作"""
        collaboration_id = f"collab_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        collaboration_data["id"] = collaboration_id
        collaboration_data["start_time"] = datetime.now()
        
        self.collaborations[collaboration_id] = collaboration_data
        
        # 更新智能体协作计数
        agent_id = collaboration_data.get("agent_id")
        if agent_id in self.performance_data:
            self.performance_data[agent_id]["collaboration_count"] += 1
            self.performance_data[agent_id]["last_activity"] = datetime.now()
        
        return collaboration_id
    
    async def get_collaborations(self, 
                               agent_id: Optional[str] = None,
                               session_id: Optional[str] = None,
                               limit: int = 100) -> List[Dict[str, Any]]:
        """获取协作记录"""
        collaborations = list(self.collaborations.values())
        
        if agent_id:
            collaborations = [
                c for c in collaborations 
                if c["agent_id"] == agent_id or c["partner_agent_id"] == agent_id
            ]
        
        if session_id:
            collaborations = [c for c in collaborations if c["session_id"] == session_id]
        
        # 按时间排序
        collaborations.sort(key=lambda x: x["start_time"], reverse=True)
        
        return collaborations[:limit]


# 全局服务实例
agent_service = AgentManagementService()


# API端点定义
@router.post("/", response_model=Dict[str, str])
async def create_agent(
    agent_data: AgentCreateRequest,
    created_by: str = Query("system", description="创建者")
):
    """创建新的智能体"""
    try:
        agent_id = await agent_service.create_agent(agent_data, created_by)
        return {
            "status": "success",
            "message": "智能体创建成功",
            "agent_id": agent_id
        }
    except Exception as e:
        logger.error(f"创建智能体失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    agent_type: Optional[AgentType] = Query(None, description="智能体类型"),
    status: Optional[AgentStatus] = Query(None, description="状态"),
    tags: Optional[str] = Query(None, description="标签，逗号分隔"),
    limit: int = Query(100, ge=1, le=1000, description="限制数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """获取智能体列表"""
    try:
        tag_list = tags.split(",") if tags else None
        agents = await agent_service.list_agents(agent_type, status, tag_list, limit, offset)
        
        response_agents = []
        for agent in agents:
            response_agents.append(AgentResponse(
                id=agent["id"],
                agent_type=AgentType(agent["agent_type"]),
                name=agent["name"],
                description=agent["description"],
                status=AgentStatus(agent["status"]),
                capabilities=[AgentCapability(**cap) for cap in agent["capabilities"]],
                configuration=AgentConfiguration(**agent["configuration"]),
                version=agent["version"],
                tags=agent["tags"],
                created_at=agent["created_at"],
                updated_at=agent["updated_at"],
                created_by=agent["created_by"],
                metadata=agent["metadata"]
            ))
        
        return response_agents
    except Exception as e:
        logger.error(f"获取智能体列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: str = Path(..., description="智能体ID")):
    """获取指定智能体信息"""
    agent = await agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    return AgentResponse(
        id=agent["id"],
        agent_type=AgentType(agent["agent_type"]),
        name=agent["name"],
        description=agent["description"],
        status=AgentStatus(agent["status"]),
        capabilities=[AgentCapability(**cap) for cap in agent["capabilities"]],
        configuration=AgentConfiguration(**agent["configuration"]),
        version=agent["version"],
        tags=agent["tags"],
        created_at=agent["created_at"],
        updated_at=agent["updated_at"],
        created_by=agent["created_by"],
        metadata=agent["metadata"]
    )


@router.put("/{agent_id}", response_model=Dict[str, str])
async def update_agent(
    agent_id: str = Path(..., description="智能体ID"),
    update_data: AgentUpdateRequest = None
):
    """更新智能体信息"""
    success = await agent_service.update_agent(agent_id, update_data)
    if not success:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    return {
        "status": "success",
        "message": "智能体更新成功",
        "agent_id": agent_id
    }


@router.delete("/{agent_id}", response_model=Dict[str, str])
async def delete_agent(agent_id: str = Path(..., description="智能体ID")):
    """删除智能体"""
    try:
        success = await agent_service.delete_agent(agent_id)
        if not success:
            raise HTTPException(status_code=404, detail="智能体不存在")
        
        return {
            "status": "success",
            "message": "智能体删除成功",
            "agent_id": agent_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除智能体失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{agent_id}/stats", response_model=AgentStats)
async def get_agent_statistics(agent_id: str = Path(..., description="智能体ID")):
    """获取智能体统计信息"""
    stats = await agent_service.get_agent_stats(agent_id)
    if not stats:
        raise HTTPException(status_code=404, detail="智能体不存在或无统计数据")
    
    return AgentStats(**stats)


@router.post("/{agent_id}/start", response_model=Dict[str, str])
async def start_agent(agent_id: str = Path(..., description="智能体ID")):
    """启动智能体"""
    agent = await agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    if agent["status"] == AgentStatus.ACTIVE.value:
        return {
            "status": "info",
            "message": "智能体已经在运行中",
            "agent_id": agent_id
        }
    
    # 更新状态为活跃
    update_data = AgentUpdateRequest(status=AgentStatus.ACTIVE)
    await agent_service.update_agent(agent_id, update_data)
    
    return {
        "status": "success",
        "message": "智能体启动成功",
        "agent_id": agent_id
    }


@router.post("/{agent_id}/stop", response_model=Dict[str, str])
async def stop_agent(agent_id: str = Path(..., description="智能体ID")):
    """停止智能体"""
    agent = await agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    if agent["status"] == AgentStatus.INACTIVE.value:
        return {
            "status": "info",
            "message": "智能体已经停止",
            "agent_id": agent_id
        }
    
    # 更新状态为非活跃
    update_data = AgentUpdateRequest(status=AgentStatus.INACTIVE)
    await agent_service.update_agent(agent_id, update_data)
    
    return {
        "status": "success",
        "message": "智能体停止成功",
        "agent_id": agent_id
    }


@router.get("/{agent_id}/collaborations", response_model=List[CollaborationRecord])
async def get_agent_collaborations(
    agent_id: str = Path(..., description="智能体ID"),
    session_id: Optional[str] = Query(None, description="会话ID"),
    limit: int = Query(100, ge=1, le=1000, description="限制数量")
):
    """获取智能体协作记录"""
    collaborations = await agent_service.get_collaborations(agent_id, session_id, limit)
    
    response_collaborations = []
    for collab in collaborations:
        response_collaborations.append(CollaborationRecord(
            id=collab["id"],
            session_id=collab["session_id"],
            agent_id=collab["agent_id"],
            partner_agent_id=collab["partner_agent_id"],
            collaboration_type=CollaborationType(collab["collaboration_type"]),
            message_content=collab["message_content"],
            priority=collab["priority"],
            status=collab["status"],
            start_time=collab["start_time"],
            end_time=collab.get("end_time"),
            duration_ms=collab.get("duration_ms"),
            result=collab.get("result")
        ))
    
    return response_collaborations


@router.post("/{agent_id}/collaborate", response_model=Dict[str, str])
async def initiate_collaboration(
    agent_id: str = Path(..., description="发起协作的智能体ID"),
    collaboration_data: Dict[str, Any] = None
):
    """发起智能体间协作"""
    try:
        # 验证智能体存在
        agent = await agent_service.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="智能体不存在")
        
        partner_agent_id = collaboration_data.get("partner_agent_id")
        partner_agent = await agent_service.get_agent(partner_agent_id)
        if not partner_agent:
            raise HTTPException(status_code=404, detail="协作伙伴智能体不存在")
        
        # 记录协作
        collab_data = {
            "session_id": collaboration_data.get("session_id", ""),
            "agent_id": agent_id,
            "partner_agent_id": partner_agent_id,
            "collaboration_type": collaboration_data.get("collaboration_type", "request"),
            "message_content": collaboration_data.get("message_content", {}),
            "priority": collaboration_data.get("priority", 5),
            "status": "pending"
        }
        
        collaboration_id = await agent_service.record_collaboration(collab_data)
        
        return {
            "status": "success",
            "message": "协作请求发起成功",
            "collaboration_id": collaboration_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"发起协作失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=Dict[str, Any])
async def get_system_health():
    """获取智能体系统健康状态"""
    try:
        agents = await agent_service.list_agents()
        
        total_agents = len(agents)
        active_agents = len([a for a in agents if a["status"] == "active"])
        inactive_agents = len([a for a in agents if a["status"] == "inactive"])
        error_agents = len([a for a in agents if a["status"] == "error"])
        
        # 获取协作统计
        all_collaborations = await agent_service.get_collaborations()
        total_collaborations = len(all_collaborations)
        recent_collaborations = len([
            c for c in all_collaborations 
            if (datetime.now() - c["start_time"]).total_seconds() < 3600  # 最近1小时
        ])
        
        return {
            "status": "healthy" if error_agents == 0 else "warning",
            "timestamp": datetime.now(),
            "agent_summary": {
                "total": total_agents,
                "active": active_agents,
                "inactive": inactive_agents,
                "error": error_agents
            },
            "collaboration_summary": {
                "total_collaborations": total_collaborations,
                "recent_collaborations": recent_collaborations
            },
            "system_uptime": "healthy",
            "message": "智能体系统运行正常" if error_agents == 0 else f"发现{error_agents}个异常智能体"
        }
    except Exception as e:
        logger.error(f"获取系统健康状态失败: {e}")
        return {
            "status": "error",
            "timestamp": datetime.now(),
            "message": f"系统健康检查失败: {str(e)}"
        }


# 导出路由器
__all__ = ["router", "agent_service"]