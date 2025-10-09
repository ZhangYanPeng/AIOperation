"""
诊断服务类
"""
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from sqlalchemy.orm import selectinload
from app.models.database import (
    DiagnosisSession, SessionMessage, ExecutionStep, 
    SessionStatus, MessageType, ExecutionStatus, ActionType
)
from app.models.schemas.diagnosis import (
    DiagnosisSessionCreate, DiagnosisSessionResponse,
    SessionMessageCreate, SessionMessageResponse,
    DiagnosisSessionDetail, ExecutionStepResponse
)
from app.core.logging import get_logger
from app.services.cache.smart_cache import get_smart_cache_manager, cache_with_compression, get_or_cache
from agents.coordinator import get_agent_coordinator

logger = get_logger(__name__)


class DiagnosisService:
    """诊断服务（增强缓存版）"""
    
    def __init__(self):
        self.coordinator = get_agent_coordinator()
        self.cache_manager = get_smart_cache_manager()
    
    async def create_session(
        self,
        db: AsyncSession,
        user_id: str,
        session_data: DiagnosisSessionCreate
    ) -> DiagnosisSessionResponse:
        """创建诊断会话"""
        session = DiagnosisSession(
            id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            problem_description=session_data.problem_description,
            initial_context=session_data.initial_context,
            status=SessionStatus.ACTIVE
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        
        logger.info("Diagnosis session created", session_id=str(session.id), user_id=user_id)
        
        return DiagnosisSessionResponse.from_orm(session)
    
    async def get_session(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str
    ) -> Optional[DiagnosisSessionResponse]:
        """获取诊断会话（带缓存）"""
        cache_key = f"diagnosis:session:{session_id}:{user_id}"
        
        # 尝试从缓存获取
        cached_session = await self.cache_manager.get_with_stats(cache_key, "diagnosis")
        if cached_session:
            return DiagnosisSessionResponse(**cached_session)
        
        # 从数据库获取
        stmt = select(DiagnosisSession).where(
            DiagnosisSession.id == uuid.UUID(session_id),
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if session:
            session_response = DiagnosisSessionResponse.from_orm(session)
            # 缓存结果（短期缓存，因为会话状态可能变化）
            await self.cache_manager.set_with_compression(
                cache_key, 
                session_response.dict(), 
                expire=300,  # 5分钟缓存
                category="diagnosis"
            )
            return session_response
        return None
    
    async def get_session_detail(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str
    ) -> Optional[DiagnosisSessionDetail]:
        """获取诊断会话详情"""
        stmt = select(DiagnosisSession).options(
            selectinload(DiagnosisSession.messages),
            selectinload(DiagnosisSession.execution_steps)
        ).where(
            DiagnosisSession.id == uuid.UUID(session_id),
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session:
            return None
        
        # 转换消息
        messages = [
            SessionMessageResponse.from_orm(msg) 
            for msg in sorted(session.messages, key=lambda x: x.created_at)
        ]
        
        # 转换执行步骤
        execution_steps = [
            ExecutionStepResponse.from_orm(step)
            for step in sorted(session.execution_steps, key=lambda x: x.step_sequence)
        ]
        
        return DiagnosisSessionDetail(
            session=DiagnosisSessionResponse.from_orm(session),
            messages=messages,
            execution_steps=execution_steps
        )
    
    async def list_sessions(
        self,
        db: AsyncSession,
        user_id: str,
        page: int = 1,
        size: int = 20,
        status: Optional[SessionStatus] = None
    ) -> tuple[List[DiagnosisSessionResponse], int]:
        """获取用户的诊断会话列表"""
        # 构建查询
        stmt = select(DiagnosisSession).where(
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        
        if status:
            stmt = stmt.where(DiagnosisSession.status == status)
        
        # 计算总数
        count_stmt = select(func.count(DiagnosisSession.id)).where(
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        if status:
            count_stmt = count_stmt.where(DiagnosisSession.status == status)
        
        count_result = await db.execute(count_stmt)
        total = count_result.scalar()
        
        # 分页查询
        stmt = stmt.order_by(desc(DiagnosisSession.created_at)).offset(
            (page - 1) * size
        ).limit(size)
        
        result = await db.execute(stmt)
        sessions = result.scalars().all()
        
        session_responses = [
            DiagnosisSessionResponse.from_orm(session) 
            for session in sessions
        ]
        
        return session_responses, total
    
    async def invalidate_session_cache(self, session_id: str, user_id: str):
        """失效会话相关缓存"""
        cache_keys = [
            f"diagnosis:session:{session_id}:{user_id}",
            f"diagnosis:detail:{session_id}:{user_id}",
            f"diagnosis:messages:{session_id}"
        ]
        
        for key in cache_keys:
            try:
                await self.cache_manager.cache.delete(key)
            except Exception as e:
                logger.warning(f"Failed to invalidate cache key {key}: {e}")
    
    async def add_message(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str,
        message_data: SessionMessageCreate,
        model_name: Optional[str] = None,
        token_count: Optional[int] = None
    ) -> SessionMessageResponse:
        """添加会话消息"""
        # 验证会话存在且属于用户
        session = await self.get_session(db, session_id, user_id)
        if not session:
            raise ValueError("Session not found")
        
        message = SessionMessage(
            id=uuid.uuid4(),
            session_id=uuid.UUID(session_id),
            message_type=message_data.message_type,
            content=message_data.content,
            model_name=model_name,
            token_count=token_count
        )
        
        db.add(message)
        await db.commit()
        await db.refresh(message)
        
        # 失效相关缓存
        await self.invalidate_session_cache(session_id, user_id)
        
        return SessionMessageResponse.from_orm(message)
    
    async def add_execution_step(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str,
        step_sequence: int,
        description: str,
        action_type: ActionType,
        action_config: Optional[Dict[str, Any]] = None
    ) -> ExecutionStepResponse:
        """添加执行步骤"""
        # 验证会话存在且属于用户
        session = await self.get_session(db, session_id, user_id)
        if not session:
            raise ValueError("Session not found")
        
        step = ExecutionStep(
            id=uuid.uuid4(),
            session_id=uuid.UUID(session_id),
            step_sequence=step_sequence,
            description=description,
            action_type=action_type,
            action_config=action_config,
            status=ExecutionStatus.PENDING
        )
        
        db.add(step)
        await db.commit()
        await db.refresh(step)
        
        return ExecutionStepResponse.from_orm(step)
    
    async def update_execution_step(
        self,
        db: AsyncSession,
        step_id: str,
        user_id: str,
        execution_result: Optional[Dict[str, Any]] = None,
        status: Optional[ExecutionStatus] = None,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None
    ) -> Optional[ExecutionStepResponse]:
        """更新执行步骤"""
        # 查找步骤并验证权限
        stmt = select(ExecutionStep).join(DiagnosisSession).where(
            ExecutionStep.id == uuid.UUID(step_id),
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        result = await db.execute(stmt)
        step = result.scalar_one_or_none()
        
        if not step:
            return None
        
        # 更新字段
        if execution_result is not None:
            step.execution_result = execution_result
        if status is not None:
            step.status = status
        if error_message is not None:
            step.error_message = error_message
        if duration_ms is not None:
            step.duration_ms = duration_ms
        
        await db.commit()
        await db.refresh(step)
        
        return ExecutionStepResponse.from_orm(step)
    
    async def update_session_status(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str,
        status: SessionStatus,
        summary: Optional[str] = None,
        solution_steps: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[DiagnosisSessionResponse]:
        """更新会话状态"""
        stmt = select(DiagnosisSession).where(
            DiagnosisSession.id == uuid.UUID(session_id),
            DiagnosisSession.user_id == uuid.UUID(user_id)
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session:
            return None
        
        session.status = status
        if summary is not None:
            session.summary = summary
        if solution_steps is not None:
            session.solution_steps = solution_steps
        
        await db.commit()
        await db.refresh(session)
        
        return DiagnosisSessionResponse.from_orm(session)
    
    async def process_stream_diagnosis(
        self,
        session_id: str,
        user_message: str,
        context: Optional[Dict[str, Any]] = None
    ):
        """处理流式诊断"""
<<<<<<< HEAD
        # 检查是否为执行结果反馈
        is_execution_result = context and context.get('is_execution_result', False)
        
        logger.info(f"Processing stream diagnosis: session_id={session_id}, is_execution_result={is_execution_result}, user_message={user_message[:50]}...")
        
        if is_execution_result:
            # 处理执行反馈
            execution_result = {
                'content': user_message,
                'timestamp': context.get('timestamp'),
                'session_context': context.get('session_context', {})
            }
            
            logger.info(f"Processing execution feedback: {execution_result}")
            
            async for chunk in self.coordinator.process_execution_feedback(
                session_id=session_id,
                execution_result=execution_result
            ):
                yield chunk
        else:
            # 处理新用户消息
            logger.info(f"Processing new user message: {user_message}")
            
            async for chunk in self.coordinator.stream_process_user_message(
                session_id=session_id,
                user_message=user_message,
                message_type="diagnosis_request",
                context=context
            ):
                yield chunk
=======
        async for chunk in self.coordinator.stream_process_user_message(
            session_id=session_id,
            user_message=user_message,
            message_type="diagnosis_request",
            context=context
        ):
            yield chunk
>>>>>>> f940991654d19faf55063af75fb704a4278907c8
    
    async def process_feedback(
        self,
        session_id: str,
        feedback_data: Dict[str, Any]
    ):
        """处理执行反馈"""
        return await self.coordinator.handle_feedback(session_id, feedback_data)


from sqlalchemy import func