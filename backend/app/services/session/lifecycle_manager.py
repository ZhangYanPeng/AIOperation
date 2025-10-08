"""
会话生命周期管理和状态转换机制
"""
import asyncio
import time
from typing import Dict, List, Any, Optional, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
import json
from datetime import datetime, timedelta

from app.services.session.session_request import SessionRequest, SessionStatus, ProblemSeverity
from app.core.logging import get_logger

logger = get_logger(__name__)


class SessionEvent(str, Enum):
    """会话事件"""
    CREATED = "created"
    ACTIVATED = "activated"
    PROCESSING_STARTED = "processing_started"
    STEP_COMPLETED = "step_completed"
    USER_INPUT_REQUIRED = "user_input_required"
    USER_INPUT_RECEIVED = "user_input_received"
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_RECEIVED = "approval_received"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    ERROR_OCCURRED = "error_occurred"


class TransitionTrigger(str, Enum):
    """状态转换触发器"""
    AUTO = "auto"  # 自动触发
    USER_ACTION = "user_action"  # 用户操作触发
    SYSTEM_EVENT = "system_event"  # 系统事件触发
    TIMEOUT = "timeout"  # 超时触发
    ERROR = "error"  # 错误触发


@dataclass
class StateTransition:
    """状态转换定义"""
    from_state: SessionStatus
    to_state: SessionStatus
    event: SessionEvent
    trigger: TransitionTrigger
    condition: Optional[Callable] = None  # 转换条件函数
    action: Optional[Callable] = None  # 转换时执行的动作
    description: str = ""


@dataclass
class SessionHistoryEntry:
    """会话历史记录条目"""
    timestamp: float
    event: SessionEvent
    previous_state: SessionStatus
    current_state: SessionStatus
    trigger: TransitionTrigger
    metadata: Dict[str, Any] = field(default_factory=dict)
    description: str = ""


@dataclass
class SessionMetrics:
    """会话指标"""
    total_execution_time: float = 0.0
    processing_time: float = 0.0
    waiting_time: float = 0.0
    step_count: int = 0
    user_interactions: int = 0
    errors_count: int = 0
    retries_count: int = 0
    api_calls_count: int = 0


@dataclass
class Session:
    """会话实体"""
    session_id: str
    request: SessionRequest
    status: SessionStatus = SessionStatus.CREATED
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    
    # 时间相关
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    expires_at: Optional[float] = None
    
    # 状态相关
    current_step: Optional[str] = None
    progress_percentage: float = 0.0
    last_error: Optional[str] = None
    
    # 历史记录
    history: List[SessionHistoryEntry] = field(default_factory=list)
    
    # 上下文数据
    context_data: Dict[str, Any] = field(default_factory=dict)
    
    # 指标
    metrics: SessionMetrics = field(default_factory=SessionMetrics)
    
    # 配置
    auto_save_interval: int = 60  # 自动保存间隔（秒）
    max_idle_time: int = 3600  # 最大空闲时间（秒）
    
    def __post_init__(self):
        # 设置过期时间
        if self.expires_at is None:
            # 根据问题严重性设置不同的过期时间
            severity_timeouts = {
                ProblemSeverity.EMERGENCY: 24 * 3600,  # 24小时
                ProblemSeverity.CRITICAL: 48 * 3600,   # 48小时
                ProblemSeverity.HIGH: 72 * 3600,       # 72小时
                ProblemSeverity.MEDIUM: 7 * 24 * 3600, # 7天
                ProblemSeverity.LOW: 14 * 24 * 3600    # 14天
            }
            timeout = severity_timeouts.get(
                self.request.problem_description.severity, 
                7 * 24 * 3600
            )
            self.expires_at = self.created_at + timeout


class SessionStateManager:
    """会话状态管理器"""
    
    def __init__(self):
        self.state_machine = self._build_state_machine()
        self.event_handlers: Dict[SessionEvent, List[Callable]] = {}
        self.state_change_handlers: Dict[SessionStatus, List[Callable]] = {}
        
    def _build_state_machine(self) -> Dict[SessionStatus, List[StateTransition]]:
        """构建状态机"""
        transitions = [
            # 从 CREATED 状态的转换
            StateTransition(
                from_state=SessionStatus.CREATED,
                to_state=SessionStatus.ACTIVE,
                event=SessionEvent.ACTIVATED,
                trigger=TransitionTrigger.USER_ACTION,
                description="会话被激活"
            ),
            StateTransition(
                from_state=SessionStatus.CREATED,
                to_state=SessionStatus.CANCELLED,
                event=SessionEvent.CANCELLED,
                trigger=TransitionTrigger.USER_ACTION,
                description="会话被取消"
            ),
            StateTransition(
                from_state=SessionStatus.CREATED,
                to_state=SessionStatus.EXPIRED,
                event=SessionEvent.EXPIRED,
                trigger=TransitionTrigger.TIMEOUT,
                description="会话过期"
            ),
            
            # 从 ACTIVE 状态的转换
            StateTransition(
                from_state=SessionStatus.ACTIVE,
                to_state=SessionStatus.PROCESSING,
                event=SessionEvent.PROCESSING_STARTED,
                trigger=TransitionTrigger.AUTO,
                description="开始处理"
            ),
            StateTransition(
                from_state=SessionStatus.ACTIVE,
                to_state=SessionStatus.PAUSED,
                event=SessionEvent.PAUSED,
                trigger=TransitionTrigger.USER_ACTION,
                description="会话被暂停"
            ),
            StateTransition(
                from_state=SessionStatus.ACTIVE,
                to_state=SessionStatus.CANCELLED,
                event=SessionEvent.CANCELLED,
                trigger=TransitionTrigger.USER_ACTION,
                description="会话被取消"
            ),
            
            # 从 PROCESSING 状态的转换
            StateTransition(
                from_state=SessionStatus.PROCESSING,
                to_state=SessionStatus.WAITING_INPUT,
                event=SessionEvent.USER_INPUT_REQUIRED,
                trigger=TransitionTrigger.SYSTEM_EVENT,
                description="需要用户输入"
            ),
            StateTransition(
                from_state=SessionStatus.PROCESSING,
                to_state=SessionStatus.COMPLETED,
                event=SessionEvent.COMPLETED,
                trigger=TransitionTrigger.AUTO,
                description="处理完成"
            ),
            StateTransition(
                from_state=SessionStatus.PROCESSING,
                to_state=SessionStatus.FAILED,
                event=SessionEvent.FAILED,
                trigger=TransitionTrigger.ERROR,
                description="处理失败"
            ),
            StateTransition(
                from_state=SessionStatus.PROCESSING,
                to_state=SessionStatus.PAUSED,
                event=SessionEvent.PAUSED,
                trigger=TransitionTrigger.USER_ACTION,
                description="处理被暂停"
            ),
            
            # 从 WAITING_INPUT 状态的转换
            StateTransition(
                from_state=SessionStatus.WAITING_INPUT,
                to_state=SessionStatus.PROCESSING,
                event=SessionEvent.USER_INPUT_RECEIVED,
                trigger=TransitionTrigger.USER_ACTION,
                description="收到用户输入，继续处理"
            ),
            StateTransition(
                from_state=SessionStatus.WAITING_INPUT,
                to_state=SessionStatus.EXPIRED,
                event=SessionEvent.EXPIRED,
                trigger=TransitionTrigger.TIMEOUT,
                description="等待用户输入超时"
            ),
            StateTransition(
                from_state=SessionStatus.WAITING_INPUT,
                to_state=SessionStatus.CANCELLED,
                event=SessionEvent.CANCELLED,
                trigger=TransitionTrigger.USER_ACTION,
                description="等待期间被取消"
            ),
            
            # 从 PAUSED 状态的转换
            StateTransition(
                from_state=SessionStatus.PAUSED,
                to_state=SessionStatus.ACTIVE,
                event=SessionEvent.RESUMED,
                trigger=TransitionTrigger.USER_ACTION,
                description="会话恢复"
            ),
            StateTransition(
                from_state=SessionStatus.PAUSED,
                to_state=SessionStatus.CANCELLED,
                event=SessionEvent.CANCELLED,
                trigger=TransitionTrigger.USER_ACTION,
                description="暂停期间被取消"
            ),
            StateTransition(
                from_state=SessionStatus.PAUSED,
                to_state=SessionStatus.EXPIRED,
                event=SessionEvent.EXPIRED,
                trigger=TransitionTrigger.TIMEOUT,
                description="暂停期间过期"
            ),
            
            # 错误处理转换
            StateTransition(
                from_state=SessionStatus.PROCESSING,
                to_state=SessionStatus.FAILED,
                event=SessionEvent.ERROR_OCCURRED,
                trigger=TransitionTrigger.ERROR,
                description="处理过程中发生错误"
            ),
        ]
        
        # 构建状态机字典
        state_machine = {}
        for transition in transitions:
            if transition.from_state not in state_machine:
                state_machine[transition.from_state] = []
            state_machine[transition.from_state].append(transition)
        
        return state_machine
    
    def can_transition(self, session: Session, event: SessionEvent) -> bool:
        """检查是否可以进行状态转换"""
        current_state = session.status
        
        if current_state not in self.state_machine:
            return False
        
        valid_transitions = self.state_machine[current_state]
        for transition in valid_transitions:
            if transition.event == event:
                # 检查转换条件
                if transition.condition is None or transition.condition(session):
                    return True
        
        return False
    
    async def transition(
        self, 
        session: Session, 
        event: SessionEvent, 
        trigger: TransitionTrigger = TransitionTrigger.AUTO,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """执行状态转换"""
        current_state = session.status
        
        if not self.can_transition(session, event):
            logger.warning(f"Invalid state transition: {current_state} -> {event}")
            return False
        
        # 查找目标状态
        valid_transitions = self.state_machine[current_state]
        target_transition = None
        
        for transition in valid_transitions:
            if transition.event == event:
                target_transition = transition
                break
        
        if not target_transition:
            return False
        
        # 记录转换前状态
        previous_state = session.status
        
        try:
            # 执行转换动作
            if target_transition.action:
                await target_transition.action(session)
            
            # 更新会话状态
            session.status = target_transition.to_state
            session.updated_at = time.time()
            
            # 更新时间戳
            if target_transition.to_state == SessionStatus.ACTIVE and session.started_at is None:
                session.started_at = time.time()
            elif target_transition.to_state in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]:
                session.completed_at = time.time()
            
            # 记录历史
            history_entry = SessionHistoryEntry(
                timestamp=session.updated_at,
                event=event,
                previous_state=previous_state,
                current_state=session.status,
                trigger=trigger,
                metadata=metadata or {},
                description=target_transition.description
            )
            session.history.append(history_entry)
            
            # 触发事件处理器
            await self._trigger_event_handlers(session, event, metadata)
            await self._trigger_state_change_handlers(session, previous_state, session.status)
            
            logger.info(f"Session {session.session_id} transitioned from {previous_state} to {session.status}")
            return True
            
        except Exception as e:
            logger.error(f"State transition failed: {e}")
            # 回滚状态
            session.status = previous_state
            return False
    
    async def _trigger_event_handlers(
        self, 
        session: Session, 
        event: SessionEvent, 
        metadata: Dict[str, Any]
    ):
        """触发事件处理器"""
        if event in self.event_handlers:
            for handler in self.event_handlers[event]:
                try:
                    await handler(session, event, metadata)
                except Exception as e:
                    logger.error(f"Event handler failed: {e}")
    
    async def _trigger_state_change_handlers(
        self, 
        session: Session, 
        previous_state: SessionStatus, 
        current_state: SessionStatus
    ):
        """触发状态变更处理器"""
        if current_state in self.state_change_handlers:
            for handler in self.state_change_handlers[current_state]:
                try:
                    await handler(session, previous_state, current_state)
                except Exception as e:
                    logger.error(f"State change handler failed: {e}")
    
    def register_event_handler(self, event: SessionEvent, handler: Callable):
        """注册事件处理器"""
        if event not in self.event_handlers:
            self.event_handlers[event] = []
        self.event_handlers[event].append(handler)
    
    def register_state_change_handler(self, state: SessionStatus, handler: Callable):
        """注册状态变更处理器"""
        if state not in self.state_change_handlers:
            self.state_change_handlers[state] = []
        self.state_change_handlers[state].append(handler)


class SessionLifecycleManager:
    """会话生命周期管理器"""
    
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self.state_manager = SessionStateManager()
        self.background_tasks: Set[asyncio.Task] = set()
        
        # 注册默认事件处理器
        self._register_default_handlers()
        
        # 启动后台任务
        self._start_background_tasks()
    
    def _register_default_handlers(self):
        """注册默认事件处理器"""
        # 会话完成处理器
        async def on_session_completed(session: Session, prev_state: SessionStatus, curr_state: SessionStatus):
            session.metrics.total_execution_time = time.time() - session.created_at
            logger.info(f"Session {session.session_id} completed in {session.metrics.total_execution_time:.2f}s")
        
        # 会话失败处理器
        async def on_session_failed(session: Session, prev_state: SessionStatus, curr_state: SessionStatus):
            session.metrics.errors_count += 1
            logger.error(f"Session {session.session_id} failed: {session.last_error}")
        
        # 用户输入需求处理器
        async def on_user_input_required(session: Session, event: SessionEvent, metadata: Dict[str, Any]):
            session.metrics.user_interactions += 1
            logger.info(f"Session {session.session_id} requires user input")
        
        self.state_manager.register_state_change_handler(SessionStatus.COMPLETED, on_session_completed)
        self.state_manager.register_state_change_handler(SessionStatus.FAILED, on_session_failed)
        self.state_manager.register_event_handler(SessionEvent.USER_INPUT_REQUIRED, on_user_input_required)
    
    def _start_background_tasks(self):
        """启动后台任务"""
        # 会话清理任务
        cleanup_task = asyncio.create_task(self._session_cleanup_loop())
        self.background_tasks.add(cleanup_task)
        cleanup_task.add_done_callback(self.background_tasks.discard)
        
        # 会话监控任务
        monitor_task = asyncio.create_task(self._session_monitor_loop())
        self.background_tasks.add(monitor_task)
        monitor_task.add_done_callback(self.background_tasks.discard)
    
    async def create_session(self, request: SessionRequest) -> Session:
        """创建新会话"""
        session = Session(
            session_id=request.session_id,
            request=request,
            status=SessionStatus.CREATED
        )
        
        # 保存会话
        self.sessions[session.session_id] = session
        
        # 触发创建事件
        await self.state_manager.transition(
            session, 
            SessionEvent.CREATED, 
            TransitionTrigger.SYSTEM_EVENT,
            {"creator": request.created_by}
        )
        
        logger.info(f"Created session {session.session_id}")
        return session
    
    async def activate_session(self, session_id: str) -> bool:
        """激活会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.ACTIVATED, 
            TransitionTrigger.USER_ACTION
        )
    
    async def start_processing(self, session_id: str) -> bool:
        """开始处理会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.PROCESSING_STARTED, 
            TransitionTrigger.AUTO
        )
    
    async def require_user_input(self, session_id: str, input_request: Dict[str, Any]) -> bool:
        """请求用户输入"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.USER_INPUT_REQUIRED, 
            TransitionTrigger.SYSTEM_EVENT,
            {"input_request": input_request}
        )
    
    async def provide_user_input(self, session_id: str, user_input: Dict[str, Any]) -> bool:
        """提供用户输入"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        # 存储用户输入到上下文
        session.context_data["user_input"] = user_input
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.USER_INPUT_RECEIVED, 
            TransitionTrigger.USER_ACTION,
            {"user_input": user_input}
        )
    
    async def pause_session(self, session_id: str, reason: str = "") -> bool:
        """暂停会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.PAUSED, 
            TransitionTrigger.USER_ACTION,
            {"reason": reason}
        )
    
    async def resume_session(self, session_id: str) -> bool:
        """恢复会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.RESUMED, 
            TransitionTrigger.USER_ACTION
        )
    
    async def complete_session(self, session_id: str, result: Dict[str, Any]) -> bool:
        """完成会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        # 存储结果
        session.context_data["result"] = result
        session.progress_percentage = 100.0
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.COMPLETED, 
            TransitionTrigger.AUTO,
            {"result": result}
        )
    
    async def fail_session(self, session_id: str, error: str) -> bool:
        """使会话失败"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        session.last_error = error
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.FAILED, 
            TransitionTrigger.ERROR,
            {"error": error}
        )
    
    async def cancel_session(self, session_id: str, reason: str = "") -> bool:
        """取消会话"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        return await self.state_manager.transition(
            session, 
            SessionEvent.CANCELLED, 
            TransitionTrigger.USER_ACTION,
            {"reason": reason}
        )
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """获取会话"""
        return self.sessions.get(session_id)
    
    def list_sessions(
        self, 
        status_filter: Optional[SessionStatus] = None,
        limit: int = 100
    ) -> List[Session]:
        """列出会话"""
        sessions = list(self.sessions.values())
        
        if status_filter:
            sessions = [s for s in sessions if s.status == status_filter]
        
        # 按更新时间排序
        sessions.sort(key=lambda x: x.updated_at, reverse=True)
        
        return sessions[:limit]
    
    async def update_session_progress(self, session_id: str, progress: float, step: str = ""):
        """更新会话进度"""
        session = self.sessions.get(session_id)
        if session:
            session.progress_percentage = min(100.0, max(0.0, progress))
            if step:
                session.current_step = step
            session.updated_at = time.time()
    
    async def _session_cleanup_loop(self):
        """会话清理循环"""
        while True:
            try:
                current_time = time.time()
                expired_sessions = []
                
                for session in self.sessions.values():
                    # 检查过期会话
                    if (session.expires_at and current_time > session.expires_at and 
                        session.status not in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]):
                        expired_sessions.append(session.session_id)
                
                # 处理过期会话
                for session_id in expired_sessions:
                    await self.state_manager.transition(
                        self.sessions[session_id],
                        SessionEvent.EXPIRED,
                        TransitionTrigger.TIMEOUT
                    )
                
                # 清理已完成的旧会话（保留30天）
                cleanup_threshold = current_time - (30 * 24 * 3600)
                to_remove = []
                
                for session_id, session in self.sessions.items():
                    if (session.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED, SessionStatus.EXPIRED] and
                        session.updated_at < cleanup_threshold):
                        to_remove.append(session_id)
                
                for session_id in to_remove:
                    del self.sessions[session_id]
                    logger.info(f"Cleaned up old session {session_id}")
                
                # 每小时运行一次
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error(f"Session cleanup error: {e}")
                await asyncio.sleep(300)  # 出错时5分钟后重试
    
    async def _session_monitor_loop(self):
        """会话监控循环"""
        while True:
            try:
                current_time = time.time()
                
                for session in self.sessions.values():
                    # 监控长时间无响应的会话
                    if (session.status == SessionStatus.PROCESSING and
                        current_time - session.updated_at > session.max_idle_time):
                        logger.warning(f"Session {session.session_id} has been idle for too long")
                        # 可以选择暂停或发送提醒
                
                # 每5分钟检查一次
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"Session monitor error: {e}")
                await asyncio.sleep(60)
    
    async def shutdown(self):
        """关闭生命周期管理器"""
        # 取消所有后台任务
        for task in self.background_tasks:
            task.cancel()
        
        # 等待任务完成
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)


# 全局实例
_session_lifecycle_manager: Optional[SessionLifecycleManager] = None


def get_session_lifecycle_manager() -> SessionLifecycleManager:
    """获取会话生命周期管理器实例"""
    global _session_lifecycle_manager
    if _session_lifecycle_manager is None:
        _session_lifecycle_manager = SessionLifecycleManager()
    return _session_lifecycle_manager