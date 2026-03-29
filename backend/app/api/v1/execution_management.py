"""
执行引擎管理API接口

提供执行引擎的完整管理功能，包括：
1. API端点管理
2. 执行历史查询
3. 执行任务调度
4. 执行结果监控
5. 执行引擎配置
"""

from fastapi import APIRouter, HTTPException, Query, Path, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime, timedelta
import logging
import asyncio
import json
from enum import Enum

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/api/v1/execution", tags=["execution-management"])


class HttpMethod(str, Enum):
    """HTTP方法枚举"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class ExecutionStatus(str, Enum):
    """执行状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class ExecutionType(str, Enum):
    """执行类型枚举"""
    HTTP_REQUEST = "http_request"
    COMMAND = "command"
    SCRIPT = "script"
    DIAGNOSIS = "diagnosis"
    BATCH = "batch"


class ExecutionMethod(str, Enum):
    """执行方式枚举"""
    AUTO = "auto"
    MANUAL = "manual"
    SCHEDULED = "scheduled"


# Pydantic模型定义
class ApiEndpointRequest(BaseModel):
    """API端点请求"""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    base_url: HttpUrl = Field(..., description="基础URL")
    endpoint_path: str = Field(..., min_length=1, max_length=500)
    http_method: HttpMethod
    parameters: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)
    authentication: Dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = Field(default=30, ge=5, le=300)
    retry_config: Dict[str, Any] = Field(default_factory=dict)
    system_type: Optional[str] = None
    category: Optional[str] = None
    priority: int = Field(default=5, ge=1, le=10)


class ExecutionRequest(BaseModel):
    """执行请求"""
    execution_type: ExecutionType
    target_system: Optional[str] = None
    action_name: str = Field(..., min_length=1, max_length=200)
    action_description: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    execution_method: ExecutionMethod = ExecutionMethod.MANUAL
    session_id: Optional[str] = None
    agent_id: Optional[str] = None
    timeout_seconds: int = Field(default=60, ge=10, le=3600)
    retry_count: int = Field(default=0, ge=0, le=5)


class ScheduledExecutionRequest(BaseModel):
    """定时执行请求"""
    execution_request: ExecutionRequest
    schedule_time: datetime
    repeat_interval_minutes: Optional[int] = Field(None, ge=1, le=10080)  # 最多一周
    max_repeats: Optional[int] = Field(None, ge=1, le=1000)
    enabled: bool = True


# 响应模型
class ApiEndpointResponse(BaseModel):
    """API端点响应"""
    id: str
    name: str
    description: Optional[str]
    base_url: str
    endpoint_path: str
    http_method: HttpMethod
    parameters: Dict[str, Any]
    headers: Dict[str, str]
    authentication: Dict[str, Any]
    timeout_seconds: int
    retry_config: Dict[str, Any]
    system_type: Optional[str]
    category: Optional[str]
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime]
    usage_count: int
    success_rate: float


class ExecutionHistoryResponse(BaseModel):
    """执行历史响应"""
    id: str
    session_id: Optional[str]
    agent_id: Optional[str]
    execution_type: ExecutionType
    target_system: Optional[str]
    action_name: str
    action_description: Optional[str]
    parameters: Dict[str, Any]
    execution_method: ExecutionMethod
    status: ExecutionStatus
    start_time: datetime
    end_time: Optional[datetime]
    duration_ms: Optional[int]
    request_data: Optional[Dict[str, Any]]
    response_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    retry_count: int
    success_rate: Optional[float]
    verification_result: Optional[Dict[str, Any]]
    impact_assessment: Optional[Dict[str, Any]]
    created_by: Optional[str]


class ExecutionStatsResponse(BaseModel):
    """执行统计响应"""
    total_executions: int
    successful_executions: int
    failed_executions: int
    pending_executions: int
    success_rate: float
    avg_duration_ms: float
    executions_by_type: Dict[str, int]
    executions_by_status: Dict[str, int]
    recent_executions: List[ExecutionHistoryResponse]


# 模拟的执行引擎管理服务
class ExecutionEngineService:
    """执行引擎管理服务"""
    
    def __init__(self):
        self.api_endpoints = {}  # endpoint_id -> endpoint_data
        self.execution_history = {}  # execution_id -> execution_data
        self.scheduled_executions = {}  # schedule_id -> schedule_data
        self._init_default_endpoints()
    
    def _init_default_endpoints(self):
        """初始化默认API端点"""
        default_endpoints = [
            {
                "id": "ep_switch_status",
                "name": "交换机端口状态查询",
                "description": "查询交换机端口状态信息",
                "base_url": "http://10.1.1.1:8080",
                "endpoint_path": "/api/switch/ports/status",
                "http_method": "GET",
                "parameters": {"port_id": {"type": "string", "required": True}},
                "headers": {"Content-Type": "application/json"},
                "authentication": {"type": "api_key", "header": "X-API-Key"},
                "timeout_seconds": 30,
                "retry_config": {"max_retries": 3, "backoff_factor": 2},
                "system_type": "network_device",
                "category": "monitoring",
                "priority": 8,
                "is_active": True,
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "last_used_at": None,
                "usage_count": 0,
                "success_rate": 100.0
            },
            {
                "id": "ep_ping_test",
                "name": "网络连通性测试",
                "description": "执行ping测试检查网络连通性",
                "base_url": "http://10.1.1.1:8080",
                "endpoint_path": "/api/network/ping",
                "http_method": "POST",
                "parameters": {"target_ip": {"type": "string", "required": True}, "count": {"type": "integer", "default": 4}},
                "headers": {"Content-Type": "application/json"},
                "authentication": {"type": "api_key", "header": "X-API-Key"},
                "timeout_seconds": 60,
                "retry_config": {"max_retries": 2, "backoff_factor": 1.5},
                "system_type": "network_tool",
                "category": "diagnostic",
                "priority": 7,
                "is_active": True,
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "last_used_at": None,
                "usage_count": 0,
                "success_rate": 95.0
            }
        ]
        
        for endpoint in default_endpoints:
            self.api_endpoints[endpoint["id"]] = endpoint
    
    async def create_api_endpoint(self, endpoint_data: ApiEndpointRequest) -> str:
        """创建API端点"""
        endpoint_id = f"ep_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        endpoint = {
            "id": endpoint_id,
            "name": endpoint_data.name,
            "description": endpoint_data.description,
            "base_url": str(endpoint_data.base_url),
            "endpoint_path": endpoint_data.endpoint_path,
            "http_method": endpoint_data.http_method.value,
            "parameters": endpoint_data.parameters,
            "headers": endpoint_data.headers,
            "authentication": endpoint_data.authentication,
            "timeout_seconds": endpoint_data.timeout_seconds,
            "retry_config": endpoint_data.retry_config,
            "system_type": endpoint_data.system_type,
            "category": endpoint_data.category,
            "priority": endpoint_data.priority,
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "last_used_at": None,
            "usage_count": 0,
            "success_rate": 100.0
        }
        
        self.api_endpoints[endpoint_id] = endpoint
        logger.info(f"创建API端点: {endpoint_id}")
        return endpoint_id
    
    async def execute_action(self, execution_request: ExecutionRequest) -> str:
        """执行操作"""
        execution_id = f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        execution = {
            "id": execution_id,
            "session_id": execution_request.session_id,
            "agent_id": execution_request.agent_id,
            "execution_type": execution_request.execution_type.value,
            "target_system": execution_request.target_system,
            "action_name": execution_request.action_name,
            "action_description": execution_request.action_description,
            "parameters": execution_request.parameters,
            "execution_method": execution_request.execution_method.value,
            "status": ExecutionStatus.PENDING.value,
            "start_time": datetime.now(),
            "end_time": None,
            "duration_ms": None,
            "request_data": None,
            "response_data": None,
            "error_message": None,
            "retry_count": 0,
            "success_rate": None,
            "verification_result": None,
            "impact_assessment": None,
            "created_by": "system"
        }
        
        self.execution_history[execution_id] = execution
        
        # 异步执行操作
        asyncio.create_task(self._execute_async(execution_id, execution_request))
        
        logger.info(f"创建执行任务: {execution_id}")
        return execution_id
    
    async def _execute_async(self, execution_id: str, request: ExecutionRequest):
        """异步执行操作"""
        execution = self.execution_history[execution_id]
        
        try:
            execution["status"] = ExecutionStatus.RUNNING.value
            
            # 模拟执行过程
            await asyncio.sleep(2)  # 模拟执行时间
            
            if request.execution_type == ExecutionType.HTTP_REQUEST:
                # 模拟HTTP请求执行
                execution["request_data"] = {
                    "url": f"http://example.com/api/{request.action_name}",
                    "method": "GET",
                    "parameters": request.parameters
                }
                execution["response_data"] = {
                    "status_code": 200,
                    "data": {"result": "success", "message": "操作执行成功"}
                }
            elif request.execution_type == ExecutionType.DIAGNOSIS:
                # 模拟诊断执行
                execution["response_data"] = {
                    "diagnosis_result": "网络连接正常",
                    "confidence": 0.95,
                    "recommendations": ["定期检查网络设备状态"]
                }
            
            execution["status"] = ExecutionStatus.COMPLETED.value
            execution["end_time"] = datetime.now()
            execution["duration_ms"] = int((execution["end_time"] - execution["start_time"]).total_seconds() * 1000)
            execution["success_rate"] = 1.0
            
            logger.info(f"执行完成: {execution_id}")
            
        except Exception as e:
            execution["status"] = ExecutionStatus.FAILED.value
            execution["error_message"] = str(e)
            execution["end_time"] = datetime.now()
            execution["duration_ms"] = int((execution["end_time"] - execution["start_time"]).total_seconds() * 1000)
            execution["success_rate"] = 0.0
            
            logger.error(f"执行失败 {execution_id}: {e}")
    
    async def get_execution_history(self, 
                                   session_id: Optional[str] = None,
                                   agent_id: Optional[str] = None,
                                   status: Optional[ExecutionStatus] = None,
                                   execution_type: Optional[ExecutionType] = None,
                                   limit: int = 100,
                                   offset: int = 0) -> List[Dict[str, Any]]:
        """获取执行历史"""
        executions = list(self.execution_history.values())
        
        # 应用过滤条件
        if session_id:
            executions = [e for e in executions if e["session_id"] == session_id]
        if agent_id:
            executions = [e for e in executions if e["agent_id"] == agent_id]
        if status:
            executions = [e for e in executions if e["status"] == status.value]
        if execution_type:
            executions = [e for e in executions if e["execution_type"] == execution_type.value]
        
        # 按时间排序
        executions.sort(key=lambda x: x["start_time"], reverse=True)
        
        # 分页
        return executions[offset:offset + limit]
    
    async def get_execution_stats(self, 
                                 start_time: Optional[datetime] = None,
                                 end_time: Optional[datetime] = None) -> Dict[str, Any]:
        """获取执行统计"""
        executions = list(self.execution_history.values())
        
        # 时间过滤
        if start_time:
            executions = [e for e in executions if e["start_time"] >= start_time]
        if end_time:
            executions = [e for e in executions if e["start_time"] <= end_time]
        
        total_executions = len(executions)
        if total_executions == 0:
            return {
                "total_executions": 0,
                "successful_executions": 0,
                "failed_executions": 0,
                "pending_executions": 0,
                "success_rate": 0.0,
                "avg_duration_ms": 0.0,
                "executions_by_type": {},
                "executions_by_status": {}
            }
        
        successful = len([e for e in executions if e["status"] == "completed"])
        failed = len([e for e in executions if e["status"] == "failed"])
        pending = len([e for e in executions if e["status"] in ["pending", "running"]])
        
        success_rate = (successful / total_executions) * 100
        
        # 计算平均执行时间
        completed_executions = [e for e in executions if e["duration_ms"] is not None]
        avg_duration = sum(e["duration_ms"] for e in completed_executions) / len(completed_executions) if completed_executions else 0
        
        # 按类型统计
        executions_by_type = {}
        for execution in executions:
            exec_type = execution["execution_type"]
            executions_by_type[exec_type] = executions_by_type.get(exec_type, 0) + 1
        
        # 按状态统计
        executions_by_status = {}
        for execution in executions:
            status = execution["status"]
            executions_by_status[status] = executions_by_status.get(status, 0) + 1
        
        return {
            "total_executions": total_executions,
            "successful_executions": successful,
            "failed_executions": failed,
            "pending_executions": pending,
            "success_rate": success_rate,
            "avg_duration_ms": avg_duration,
            "executions_by_type": executions_by_type,
            "executions_by_status": executions_by_status
        }
    
    async def cancel_execution(self, execution_id: str) -> bool:
        """取消执行"""
        if execution_id not in self.execution_history:
            return False
        
        execution = self.execution_history[execution_id]
        if execution["status"] in ["pending", "running"]:
            execution["status"] = ExecutionStatus.CANCELLED.value
            execution["end_time"] = datetime.now()
            if execution["start_time"]:
                execution["duration_ms"] = int((execution["end_time"] - execution["start_time"]).total_seconds() * 1000)
            return True
        
        return False


# 全局服务实例
execution_service = ExecutionEngineService()


# API端点定义
@router.post("/endpoints", response_model=Dict[str, str])
async def create_api_endpoint(endpoint_data: ApiEndpointRequest):
    """创建API端点"""
    try:
        endpoint_id = await execution_service.create_api_endpoint(endpoint_data)
        return {
            "status": "success",
            "message": "API端点创建成功",
            "endpoint_id": endpoint_id
        }
    except Exception as e:
        logger.error(f"创建API端点失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/endpoints", response_model=List[ApiEndpointResponse])
async def list_api_endpoints(
    system_type: Optional[str] = Query(None, description="系统类型"),
    category: Optional[str] = Query(None, description="分类"),
    is_active: Optional[bool] = Query(None, description="是否活跃"),
    limit: int = Query(100, ge=1, le=1000, description="限制数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """获取API端点列表"""
    try:
        endpoints = list(execution_service.api_endpoints.values())
        
        # 应用过滤条件
        if system_type:
            endpoints = [e for e in endpoints if e.get("system_type") == system_type]
        if category:
            endpoints = [e for e in endpoints if e.get("category") == category]
        if is_active is not None:
            endpoints = [e for e in endpoints if e["is_active"] == is_active]
        
        # 排序和分页
        endpoints.sort(key=lambda x: x["priority"], reverse=True)
        endpoints = endpoints[offset:offset + limit]
        
        response_endpoints = []
        for ep in endpoints:
            response_endpoints.append(ApiEndpointResponse(
                id=ep["id"],
                name=ep["name"],
                description=ep["description"],
                base_url=ep["base_url"],
                endpoint_path=ep["endpoint_path"],
                http_method=HttpMethod(ep["http_method"]),
                parameters=ep["parameters"],
                headers=ep["headers"],
                authentication=ep["authentication"],
                timeout_seconds=ep["timeout_seconds"],
                retry_config=ep["retry_config"],
                system_type=ep["system_type"],
                category=ep["category"],
                priority=ep["priority"],
                is_active=ep["is_active"],
                created_at=ep["created_at"],
                updated_at=ep["updated_at"],
                last_used_at=ep["last_used_at"],
                usage_count=ep["usage_count"],
                success_rate=ep["success_rate"]
            ))
        
        return response_endpoints
    except Exception as e:
        logger.error(f"获取API端点列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/execute", response_model=Dict[str, str])
async def execute_action(execution_request: ExecutionRequest):
    """执行操作"""
    try:
        execution_id = await execution_service.execute_action(execution_request)
        return {
            "status": "success",
            "message": "执行任务已创建",
            "execution_id": execution_id
        }
    except Exception as e:
        logger.error(f"执行操作失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history", response_model=List[ExecutionHistoryResponse])
async def get_execution_history(
    session_id: Optional[str] = Query(None, description="会话ID"),
    agent_id: Optional[str] = Query(None, description="智能体ID"),
    status: Optional[ExecutionStatus] = Query(None, description="执行状态"),
    execution_type: Optional[ExecutionType] = Query(None, description="执行类型"),
    limit: int = Query(100, ge=1, le=1000, description="限制数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """获取执行历史"""
    try:
        executions = await execution_service.get_execution_history(
            session_id, agent_id, status, execution_type, limit, offset
        )
        
        response_executions = []
        for exec_data in executions:
            response_executions.append(ExecutionHistoryResponse(
                id=exec_data["id"],
                session_id=exec_data["session_id"],
                agent_id=exec_data["agent_id"],
                execution_type=ExecutionType(exec_data["execution_type"]),
                target_system=exec_data["target_system"],
                action_name=exec_data["action_name"],
                action_description=exec_data["action_description"],
                parameters=exec_data["parameters"],
                execution_method=ExecutionMethod(exec_data["execution_method"]),
                status=ExecutionStatus(exec_data["status"]),
                start_time=exec_data["start_time"],
                end_time=exec_data["end_time"],
                duration_ms=exec_data["duration_ms"],
                request_data=exec_data["request_data"],
                response_data=exec_data["response_data"],
                error_message=exec_data["error_message"],
                retry_count=exec_data["retry_count"],
                success_rate=exec_data["success_rate"],
                verification_result=exec_data["verification_result"],
                impact_assessment=exec_data["impact_assessment"],
                created_by=exec_data["created_by"]
            ))
        
        return response_executions
    except Exception as e:
        logger.error(f"获取执行历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{execution_id}", response_model=ExecutionHistoryResponse)
async def get_execution_detail(execution_id: str = Path(..., description="执行ID")):
    """获取执行详情"""
    execution = execution_service.execution_history.get(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    
    return ExecutionHistoryResponse(
        id=execution["id"],
        session_id=execution["session_id"],
        agent_id=execution["agent_id"],
        execution_type=ExecutionType(execution["execution_type"]),
        target_system=execution["target_system"],
        action_name=execution["action_name"],
        action_description=execution["action_description"],
        parameters=execution["parameters"],
        execution_method=ExecutionMethod(execution["execution_method"]),
        status=ExecutionStatus(execution["status"]),
        start_time=execution["start_time"],
        end_time=execution["end_time"],
        duration_ms=execution["duration_ms"],
        request_data=execution["request_data"],
        response_data=execution["response_data"],
        error_message=execution["error_message"],
        retry_count=execution["retry_count"],
        success_rate=execution["success_rate"],
        verification_result=execution["verification_result"],
        impact_assessment=execution["impact_assessment"],
        created_by=execution["created_by"]
    )


@router.post("/history/{execution_id}/cancel", response_model=Dict[str, str])
async def cancel_execution(execution_id: str = Path(..., description="执行ID")):
    """取消执行"""
    try:
        success = await execution_service.cancel_execution(execution_id)
        if not success:
            raise HTTPException(status_code=400, detail="无法取消该执行任务")
        
        return {
            "status": "success",
            "message": "执行任务已取消",
            "execution_id": execution_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消执行失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=ExecutionStatsResponse)
async def get_execution_statistics(
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间")
):
    """获取执行统计信息"""
    try:
        stats = await execution_service.get_execution_stats(start_time, end_time)
        
        # 获取最近的执行记录
        recent_executions = await execution_service.get_execution_history(limit=10)
        
        response_recent = []
        for exec_data in recent_executions:
            response_recent.append(ExecutionHistoryResponse(
                id=exec_data["id"],
                session_id=exec_data["session_id"],
                agent_id=exec_data["agent_id"],
                execution_type=ExecutionType(exec_data["execution_type"]),
                target_system=exec_data["target_system"],
                action_name=exec_data["action_name"],
                action_description=exec_data["action_description"],
                parameters=exec_data["parameters"],
                execution_method=ExecutionMethod(exec_data["execution_method"]),
                status=ExecutionStatus(exec_data["status"]),
                start_time=exec_data["start_time"],
                end_time=exec_data["end_time"],
                duration_ms=exec_data["duration_ms"],
                request_data=exec_data["request_data"],
                response_data=exec_data["response_data"],
                error_message=exec_data["error_message"],
                retry_count=exec_data["retry_count"],
                success_rate=exec_data["success_rate"],
                verification_result=exec_data["verification_result"],
                impact_assessment=exec_data["impact_assessment"],
                created_by=exec_data["created_by"]
            ))
        
        return ExecutionStatsResponse(
            total_executions=stats["total_executions"],
            successful_executions=stats["successful_executions"],
            failed_executions=stats["failed_executions"],
            pending_executions=stats["pending_executions"],
            success_rate=stats["success_rate"],
            avg_duration_ms=stats["avg_duration_ms"],
            executions_by_type=stats["executions_by_type"],
            executions_by_status=stats["executions_by_status"],
            recent_executions=response_recent
        )
    except Exception as e:
        logger.error(f"获取执行统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 导出路由器
__all__ = ["router", "execution_service"]