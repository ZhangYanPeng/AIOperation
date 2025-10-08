"""
会话管理增强API接口

提供会话的完整生命周期管理功能，包括：
1. 增强的会话创建和配置
2. 会话状态管理和转换
3. 会话上下文操作
4. 会话协作管理
5. 会话报告和统计
"""

from fastapi import APIRouter, HTTPException, Query, Path, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import logging
import asyncio
import json
from enum import Enum

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/api/v1/sessions", tags=["session-management"])


class SessionStatus(str, Enum):
    """会话状态枚举"""
    ACTIVE = "active"
    COMPLETED = "completed"
    SUSPENDED = "suspended"
    FAILED = "failed"
    EXPIRED = "expired"


class SessionPriority(int, Enum):
    """会话优先级枚举"""
    LOW = 1
    MEDIUM = 5
    HIGH = 8
    CRITICAL = 10


class ContextOperation(str, Enum):
    """上下文操作枚举"""
    COMPRESS = "compress"
    ARCHIVE = "archive"
    RESTORE = "restore"
    CLEAR = "clear"


# Pydantic模型定义
class SystemInfo(BaseModel):
    """系统信息"""
    system_name: str = Field(..., min_length=1, max_length=100)
    system_type: str = Field(..., min_length=1, max_length=50)
    ip_address: str = Field(..., regex=r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$")
    location: Optional[str] = None
    contact_person: Optional[str] = None
    description: Optional[str] = None
    additional_info: Dict[str, Any] = Field(default_factory=dict)


class OrganizationInfo(BaseModel):
    """组织信息"""
    organization_name: str = Field(..., min_length=1, max_length=200)
    department: Optional[str] = None
    contact_email: str = Field(..., regex=r"^[^@]+@[^@]+\.[^@]+$")
    contact_phone: Optional[str] = None
    timezone: str = Field(default="Asia/Shanghai")
    emergency_contacts: List[Dict[str, str]] = Field(default_factory=list)


class ContactInfo(BaseModel):
    """联系人信息"""
    name: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., min_length=1, max_length=50)
    email: str = Field(..., regex=r"^[^@]+@[^@]+\.[^@]+$")
    phone: Optional[str] = None
    preferred_contact_method: str = Field(default="email")


class SessionCreateRequest(BaseModel):
    """会话创建请求"""
    user_id: str = Field(..., min_length=1, max_length=100)
    problem_description: str = Field(..., min_length=10, max_length=2000)
    system_info: SystemInfo
    organization_info: OrganizationInfo
    primary_contact: ContactInfo
    priority: SessionPriority = SessionPriority.MEDIUM
    category: Optional[str] = Field(None, max_length=100)
    tags: List[str] = Field(default_factory=list)
    expected_resolution_time: Optional[datetime] = None
    auto_assign_agent: bool = True
    enable_tracking: bool = True


class SessionUpdateRequest(BaseModel):
    """会话更新请求"""
    problem_description: Optional[str] = Field(None, min_length=10, max_length=2000)
    status: Optional[SessionStatus] = None
    priority: Optional[SessionPriority] = None
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    agent_id: Optional[str] = None
    resolution_notes: Optional[str] = None


class ContextOperationRequest(BaseModel):
    """上下文操作请求"""
    operation: ContextOperation
    target_date: Optional[datetime] = None
    compression_ratio: Optional[float] = Field(None, ge=0.1, le=0.9)
    archive_location: Optional[str] = None
    preserve_important: bool = True


# 响应模型
class SessionResponse(BaseModel):
    """会话响应"""
    id: str
    user_id: str
    agent_id: Optional[str]
    problem_description: str
    system_info: SystemInfo
    organization_info: OrganizationInfo
    primary_contact: ContactInfo
    status: SessionStatus
    priority: SessionPriority
    category: Optional[str]
    tags: List[str]
    diagnosis_result: Optional[Dict[str, Any]]
    solution_applied: Optional[Dict[str, Any]]
    effectiveness_tracking: bool
    user_satisfaction: Optional[float]
    resolution_time_minutes: Optional[int]
    start_time: datetime
    end_time: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]


class SessionStatsResponse(BaseModel):
    """会话统计响应"""
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    failed_sessions: int
    avg_resolution_time_minutes: float
    satisfaction_score: float
    sessions_by_priority: Dict[str, int]
    sessions_by_category: Dict[str, int]
    sessions_by_status: Dict[str, int]
    recent_sessions: List[SessionResponse]


class ContextInfoResponse(BaseModel):
    """上下文信息响应"""
    session_id: str
    total_context_items: int
    compressed_items: int
    archived_items: int
    context_size_mb: float
    last_compression: Optional[datetime]
    last_archive: Optional[datetime]
    compression_ratio: float
    storage_distribution: Dict[str, int]


# 模拟的会话管理服务
class EnhancedSessionService:
    """增强的会话管理服务"""
    
    def __init__(self):
        self.sessions = {}  # session_id -> session_data
        self.context_storage = {}  # session_id -> context_info
        self.session_collaborations = {}  # session_id -> [collaboration_data]
        
    async def create_session(self, session_request: SessionCreateRequest) -> str:
        """创建会话"""
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        session = {
            "id": session_id,
            "user_id": session_request.user_id,
            "agent_id": None,
            "problem_description": session_request.problem_description,
            "system_info": session_request.system_info.dict(),
            "organization_info": session_request.organization_info.dict(),
            "primary_contact": session_request.primary_contact.dict(),
            "status": SessionStatus.ACTIVE.value,
            "priority": session_request.priority.value,
            "category": session_request.category,
            "tags": session_request.tags,
            "diagnosis_result": None,
            "solution_applied": None,
            "effectiveness_tracking": session_request.enable_tracking,
            "user_satisfaction": None,
            "resolution_time_minutes": None,
            "start_time": datetime.now(),
            "end_time": None,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "metadata": {
                "expected_resolution_time": session_request.expected_resolution_time.isoformat() if session_request.expected_resolution_time else None,
                "auto_assign_agent": session_request.auto_assign_agent,
                "creation_source": "api"
            }
        }
        
        self.sessions[session_id] = session
        
        # 初始化上下文存储信息
        self.context_storage[session_id] = {
            "total_context_items": 0,
            "compressed_items": 0,
            "archived_items": 0,
            "context_size_mb": 0.0,
            "last_compression": None,
            "last_archive": None,
            "compression_ratio": 1.0,
            "storage_distribution": {"memory": 0, "redis": 0, "database": 0, "filesystem": 0}
        }
        
        # 如果启用自动分配智能体
        if session_request.auto_assign_agent:
            await self._auto_assign_agent(session_id, session_request)
        
        logger.info(f"创建会话: {session_id}")
        return session_id
    
    async def _auto_assign_agent(self, session_id: str, session_request: SessionCreateRequest):
        """自动分配智能体"""
        # 简化的智能体分配逻辑
        problem_keywords = session_request.problem_description.lower()
        
        if any(keyword in problem_keywords for keyword in ["网络", "连接", "ping", "路由"]):
            agent_type = "network_diagnosis"
        elif any(keyword in problem_keywords for keyword in ["服务器", "CPU", "内存", "磁盘"]):
            agent_type = "system_diagnosis"
        elif any(keyword in problem_keywords for keyword in ["数据库", "SQL", "连接池"]):
            agent_type = "database_diagnosis"
        else:
            agent_type = "general_diagnosis"
        
        # 分配对应的智能体ID（模拟）
        agent_id = f"agent_{agent_type}_001"
        self.sessions[session_id]["agent_id"] = agent_id
        self.sessions[session_id]["metadata"]["auto_assigned_agent"] = agent_id
        
        logger.info(f"自动分配智能体 {agent_id} 到会话 {session_id}")
    
    async def update_session(self, session_id: str, update_request: SessionUpdateRequest) -> bool:
        """更新会话"""
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        
        # 更新字段
        if update_request.problem_description is not None:
            session["problem_description"] = update_request.problem_description
        if update_request.status is not None:
            old_status = session["status"]
            session["status"] = update_request.status.value
            
            # 状态转换处理
            if update_request.status == SessionStatus.COMPLETED and session["end_time"] is None:
                session["end_time"] = datetime.now()
                session["resolution_time_minutes"] = int((session["end_time"] - session["start_time"]).total_seconds() / 60)
        
        if update_request.priority is not None:
            session["priority"] = update_request.priority.value
        if update_request.category is not None:
            session["category"] = update_request.category
        if update_request.tags is not None:
            session["tags"] = update_request.tags
        if update_request.agent_id is not None:
            session["agent_id"] = update_request.agent_id
        if update_request.resolution_notes is not None:
            session["metadata"]["resolution_notes"] = update_request.resolution_notes
        
        session["updated_at"] = datetime.now()
        
        logger.info(f"更新会话: {session_id}")
        return True
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        return self.sessions.get(session_id)
    
    async def list_sessions(self,
                           user_id: Optional[str] = None,
                           status: Optional[SessionStatus] = None,
                           priority: Optional[SessionPriority] = None,
                           category: Optional[str] = None,
                           agent_id: Optional[str] = None,
                           start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None,
                           limit: int = 100,
                           offset: int = 0) -> List[Dict[str, Any]]:
        """列出会话"""
        sessions = list(self.sessions.values())
        
        # 应用过滤条件
        if user_id:
            sessions = [s for s in sessions if s["user_id"] == user_id]
        if status:
            sessions = [s for s in sessions if s["status"] == status.value]
        if priority:
            sessions = [s for s in sessions if s["priority"] == priority.value]
        if category:
            sessions = [s for s in sessions if s["category"] == category]
        if agent_id:
            sessions = [s for s in sessions if s["agent_id"] == agent_id]
        if start_date:
            sessions = [s for s in sessions if s["start_time"] >= start_date]
        if end_date:
            sessions = [s for s in sessions if s["start_time"] <= end_date]
        
        # 排序（按创建时间倒序）
        sessions.sort(key=lambda x: x["created_at"], reverse=True)
        
        # 分页
        return sessions[offset:offset + limit]
    
    async def perform_context_operation(self, session_id: str, operation_request: ContextOperationRequest) -> Dict[str, Any]:
        """执行上下文操作"""
        if session_id not in self.sessions:
            raise ValueError("会话不存在")
        
        context_info = self.context_storage.get(session_id, {})
        operation_result = {"operation": operation_request.operation.value, "success": True}
        
        if operation_request.operation == ContextOperation.COMPRESS:
            # 执行压缩操作
            compression_ratio = operation_request.compression_ratio or 0.5
            original_items = context_info.get("total_context_items", 0)
            compressed_count = int(original_items * (1 - compression_ratio))
            
            context_info["compressed_items"] = compressed_count
            context_info["compression_ratio"] = compression_ratio
            context_info["last_compression"] = datetime.now()
            context_info["context_size_mb"] *= compression_ratio
            
            operation_result.update({
                "compressed_items": compressed_count,
                "compression_ratio": compression_ratio,
                "size_reduction_mb": context_info["context_size_mb"] * (1 - compression_ratio)
            })
            
        elif operation_request.operation == ContextOperation.ARCHIVE:
            # 执行归档操作
            archive_count = context_info.get("total_context_items", 0) // 2  # 归档一半
            context_info["archived_items"] = archive_count
            context_info["last_archive"] = datetime.now()
            context_info["storage_distribution"]["filesystem"] += archive_count
            context_info["storage_distribution"]["memory"] = max(0, context_info["storage_distribution"]["memory"] - archive_count)
            
            operation_result.update({
                "archived_items": archive_count,
                "archive_location": operation_request.archive_location or "default_archive"
            })
            
        elif operation_request.operation == ContextOperation.RESTORE:
            # 执行恢复操作
            restored_count = context_info.get("archived_items", 0)
            context_info["archived_items"] = 0
            context_info["storage_distribution"]["memory"] += restored_count
            context_info["storage_distribution"]["filesystem"] = max(0, context_info["storage_distribution"]["filesystem"] - restored_count)
            
            operation_result.update({
                "restored_items": restored_count
            })
            
        elif operation_request.operation == ContextOperation.CLEAR:
            # 执行清理操作
            if operation_request.preserve_important:
                # 保留重要项目，清理其他
                preserved_count = context_info.get("total_context_items", 0) // 10  # 保留10%
                cleared_count = context_info.get("total_context_items", 0) - preserved_count
                context_info["total_context_items"] = preserved_count
            else:
                # 清理所有
                cleared_count = context_info.get("total_context_items", 0)
                context_info = {
                    "total_context_items": 0,
                    "compressed_items": 0,
                    "archived_items": 0,
                    "context_size_mb": 0.0,
                    "last_compression": None,
                    "last_archive": None,
                    "compression_ratio": 1.0,
                    "storage_distribution": {"memory": 0, "redis": 0, "database": 0, "filesystem": 0}
                }
            
            operation_result.update({
                "cleared_items": cleared_count,
                "preserved_important": operation_request.preserve_important
            })
        
        self.context_storage[session_id] = context_info
        operation_result["timestamp"] = datetime.now()
        
        logger.info(f"执行上下文操作 {operation_request.operation.value} 于会话 {session_id}")
        return operation_result
    
    async def get_session_stats(self, 
                              start_date: Optional[datetime] = None,
                              end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """获取会话统计"""
        sessions = list(self.sessions.values())
        
        # 时间过滤
        if start_date:
            sessions = [s for s in sessions if s["start_time"] >= start_date]
        if end_date:
            sessions = [s for s in sessions if s["start_time"] <= end_date]
        
        if not sessions:
            return {
                "total_sessions": 0,
                "active_sessions": 0,
                "completed_sessions": 0,
                "failed_sessions": 0,
                "avg_resolution_time_minutes": 0.0,
                "satisfaction_score": 0.0,
                "sessions_by_priority": {},
                "sessions_by_category": {},
                "sessions_by_status": {}
            }
        
        total_sessions = len(sessions)
        active_sessions = len([s for s in sessions if s["status"] == "active"])
        completed_sessions = len([s for s in sessions if s["status"] == "completed"])
        failed_sessions = len([s for s in sessions if s["status"] == "failed"])
        
        # 计算平均解决时间
        resolved_sessions = [s for s in sessions if s["resolution_time_minutes"] is not None]
        avg_resolution_time = sum(s["resolution_time_minutes"] for s in resolved_sessions) / len(resolved_sessions) if resolved_sessions else 0.0
        
        # 计算满意度
        satisfied_sessions = [s for s in sessions if s["user_satisfaction"] is not None]
        satisfaction_score = sum(s["user_satisfaction"] for s in satisfied_sessions) / len(satisfied_sessions) if satisfied_sessions else 0.0
        
        # 统计分布
        sessions_by_priority = {}
        sessions_by_category = {}
        sessions_by_status = {}
        
        for session in sessions:
            # 按优先级统计
            priority = str(session["priority"])
            sessions_by_priority[priority] = sessions_by_priority.get(priority, 0) + 1
            
            # 按类别统计
            category = session["category"] or "未分类"
            sessions_by_category[category] = sessions_by_category.get(category, 0) + 1
            
            # 按状态统计
            status = session["status"]
            sessions_by_status[status] = sessions_by_status.get(status, 0) + 1
        
        return {
            "total_sessions": total_sessions,
            "active_sessions": active_sessions,
            "completed_sessions": completed_sessions,
            "failed_sessions": failed_sessions,
            "avg_resolution_time_minutes": avg_resolution_time,
            "satisfaction_score": satisfaction_score,
            "sessions_by_priority": sessions_by_priority,
            "sessions_by_category": sessions_by_category,
            "sessions_by_status": sessions_by_status
        }
    
    async def get_context_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取上下文信息"""
        if session_id not in self.sessions:
            return None
        
        context_info = self.context_storage.get(session_id, {})
        return {
            "session_id": session_id,
            **context_info
        }


# 全局服务实例
session_service = EnhancedSessionService()


# API端点定义
@router.post("/", response_model=Dict[str, str])
async def create_session(session_request: SessionCreateRequest):
    """创建新会话"""
    try:
        session_id = await session_service.create_session(session_request)
        return {
            "status": "success",
            "message": "会话创建成功",
            "session_id": session_id
        }
    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[SessionResponse])
async def list_sessions(
    user_id: Optional[str] = Query(None, description="用户ID"),
    status: Optional[SessionStatus] = Query(None, description="会话状态"),
    priority: Optional[SessionPriority] = Query(None, description="优先级"),
    category: Optional[str] = Query(None, description="分类"),
    agent_id: Optional[str] = Query(None, description="智能体ID"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    limit: int = Query(100, ge=1, le=1000, description="限制数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """获取会话列表"""
    try:
        sessions = await session_service.list_sessions(
            user_id, status, priority, category, agent_id, start_date, end_date, limit, offset
        )
        
        response_sessions = []
        for session in sessions:
            response_sessions.append(SessionResponse(
                id=session["id"],
                user_id=session["user_id"],
                agent_id=session["agent_id"],
                problem_description=session["problem_description"],
                system_info=SystemInfo(**session["system_info"]),
                organization_info=OrganizationInfo(**session["organization_info"]),
                primary_contact=ContactInfo(**session["primary_contact"]),
                status=SessionStatus(session["status"]),
                priority=SessionPriority(session["priority"]),
                category=session["category"],
                tags=session["tags"],
                diagnosis_result=session["diagnosis_result"],
                solution_applied=session["solution_applied"],
                effectiveness_tracking=session["effectiveness_tracking"],
                user_satisfaction=session["user_satisfaction"],
                resolution_time_minutes=session["resolution_time_minutes"],
                start_time=session["start_time"],
                end_time=session["end_time"],
                created_at=session["created_at"],
                updated_at=session["updated_at"],
                metadata=session["metadata"]
            ))
        
        return response_sessions
    except Exception as e:
        logger.error(f"获取会话列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str = Path(..., description="会话ID")):
    """获取指定会话"""
    session = await session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return SessionResponse(
        id=session["id"],
        user_id=session["user_id"],
        agent_id=session["agent_id"],
        problem_description=session["problem_description"],
        system_info=SystemInfo(**session["system_info"]),
        organization_info=OrganizationInfo(**session["organization_info"]),
        primary_contact=ContactInfo(**session["primary_contact"]),
        status=SessionStatus(session["status"]),
        priority=SessionPriority(session["priority"]),
        category=session["category"],
        tags=session["tags"],
        diagnosis_result=session["diagnosis_result"],
        solution_applied=session["solution_applied"],
        effectiveness_tracking=session["effectiveness_tracking"],
        user_satisfaction=session["user_satisfaction"],
        resolution_time_minutes=session["resolution_time_minutes"],
        start_time=session["start_time"],
        end_time=session["end_time"],
        created_at=session["created_at"],
        updated_at=session["updated_at"],
        metadata=session["metadata"]
    )


@router.put("/{session_id}", response_model=Dict[str, str])
async def update_session(
    session_id: str = Path(..., description="会话ID"),
    update_request: SessionUpdateRequest = None
):
    """更新会话"""
    success = await session_service.update_session(session_id, update_request)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {
        "status": "success",
        "message": "会话更新成功",
        "session_id": session_id
    }


@router.post("/{session_id}/context/operation", response_model=Dict[str, Any])
async def perform_context_operation(
    session_id: str = Path(..., description="会话ID"),
    operation_request: ContextOperationRequest = None
):
    """执行上下文操作"""
    try:
        result = await session_service.perform_context_operation(session_id, operation_request)
        return {
            "status": "success",
            "message": f"上下文{operation_request.operation.value}操作执行成功",
            "session_id": session_id,
            "operation_result": result
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"执行上下文操作失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/context", response_model=ContextInfoResponse)
async def get_session_context(session_id: str = Path(..., description="会话ID")):
    """获取会话上下文信息"""
    context_info = await session_service.get_context_info(session_id)
    if not context_info:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return ContextInfoResponse(**context_info)


@router.get("/stats/overview", response_model=SessionStatsResponse)
async def get_session_statistics(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期")
):
    """获取会话统计概览"""
    try:
        stats = await session_service.get_session_stats(start_date, end_date)
        
        # 获取最近的会话
        recent_sessions_data = await session_service.list_sessions(limit=10)
        recent_sessions = []
        
        for session in recent_sessions_data:
            recent_sessions.append(SessionResponse(
                id=session["id"],
                user_id=session["user_id"],
                agent_id=session["agent_id"],
                problem_description=session["problem_description"],
                system_info=SystemInfo(**session["system_info"]),
                organization_info=OrganizationInfo(**session["organization_info"]),
                primary_contact=ContactInfo(**session["primary_contact"]),
                status=SessionStatus(session["status"]),
                priority=SessionPriority(session["priority"]),
                category=session["category"],
                tags=session["tags"],
                diagnosis_result=session["diagnosis_result"],
                solution_applied=session["solution_applied"],
                effectiveness_tracking=session["effectiveness_tracking"],
                user_satisfaction=session["user_satisfaction"],
                resolution_time_minutes=session["resolution_time_minutes"],
                start_time=session["start_time"],
                end_time=session["end_time"],
                created_at=session["created_at"],
                updated_at=session["updated_at"],
                metadata=session["metadata"]
            ))
        
        return SessionStatsResponse(
            total_sessions=stats["total_sessions"],
            active_sessions=stats["active_sessions"],
            completed_sessions=stats["completed_sessions"],
            failed_sessions=stats["failed_sessions"],
            avg_resolution_time_minutes=stats["avg_resolution_time_minutes"],
            satisfaction_score=stats["satisfaction_score"],
            sessions_by_priority=stats["sessions_by_priority"],
            sessions_by_category=stats["sessions_by_category"],
            sessions_by_status=stats["sessions_by_status"],
            recent_sessions=recent_sessions
        )
    except Exception as e:
        logger.error(f"获取会话统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 导出路由器
__all__ = ["router", "session_service"]