"""
诊断相关API路由
"""
from typing import Optional, AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import get_session, User
from app.models.schemas.diagnosis import (
    DiagnosisSessionCreate, DiagnosisSessionResponse,
    SessionMessageCreate, SessionMessageResponse,
    DiagnosisSessionDetail, SessionListResponse,
    StreamChatRequest, ExecutionFeedbackRequest
)
from app.api.v1.auth import get_current_user
from app.services.diagnosis import DiagnosisService
from app.core.logging import get_logger
import json

router = APIRouter()
logger = get_logger(__name__)
diagnosis_service = DiagnosisService()


@router.get("/sessions", response_model=SessionListResponse)
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页大小"),
    status: Optional[str] = Query(None, description="会话状态筛选"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取诊断会话列表"""
    try:
        sessions, total = await diagnosis_service.list_sessions(
            db=db,
            user_id=str(current_user.id),
            page=page,
            size=size,
            status=status
        )
        
        return SessionListResponse(
            sessions=sessions,
            total=total,
            page=page,
            size=size
        )
    except Exception as e:
        logger.error("Failed to get diagnosis sessions", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取会话列表失败"
        )


@router.post("/sessions", response_model=DiagnosisSessionResponse)
async def create_diagnosis_session(
    session_data: DiagnosisSessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """创建新的诊断会话"""
    try:
        session = await diagnosis_service.create_session(
            db=db,
            user_id=str(current_user.id),
            session_data=session_data
        )
        
        logger.info(
            "Diagnosis session created",
            session_id=session.id,
            user_id=str(current_user.id)
        )
        
        return session
    except Exception as e:
        logger.error("Failed to create diagnosis session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建会话失败"
        )


@router.get("/sessions/{session_id}", response_model=DiagnosisSessionDetail)
async def get_diagnosis_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取特定诊断会话详情"""
    try:
        session_detail = await diagnosis_service.get_session_detail(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id)
        )
        
        if not session_detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        
        return session_detail
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get diagnosis session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取会话详情失败"
        )


@router.post("/sessions/{session_id}/stream")
async def stream_diagnosis_chat(
    session_id: str,
    request_data: StreamChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """流式诊断对话"""
    try:
        # 验证会话存在
        session = await diagnosis_service.get_session(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id)
        )
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        
        # 保存用户消息
        await diagnosis_service.add_message(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id),
            message_data=SessionMessageCreate(
                content=request_data.message,
                message_type=request_data.message_type
            )
        )
        
        async def generate_stream():
            try:
                logger.info(f"Starting stream diagnosis for session {session_id}")
                async for chunk in diagnosis_service.process_stream_diagnosis(
                    session_id=session_id,
                    user_message=request_data.message,
                    context=request_data.context
                ):
                    logger.info(f"Yielding chunk: {chunk.get('type', 'unknown')}")
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    
                # 发送结束信号
                logger.info("Stream diagnosis completed")
                yield "data: [DONE]\n\n"
            except Exception as e:
                logger.error("Stream diagnosis error", error=str(e))
                error_chunk = {
                    "type": "error",
                    "message": f"处理失败: {str(e)}"
                }
                yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to start stream diagnosis", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动流式诊断失败"
        )


@router.post("/sessions/{session_id}/feedback")
async def submit_execution_feedback(
    session_id: str,
    feedback_data: ExecutionFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """提交执行反馈"""
    try:
        # 验证会话存在
        session = await diagnosis_service.get_session(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id)
        )
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        
        # 更新执行步骤
        await diagnosis_service.update_execution_step(
            db=db,
            step_id=feedback_data.step_id,
            user_id=str(current_user.id),
            execution_result=feedback_data.execution_result
        )
        
        # 处理反馈
        response = await diagnosis_service.process_feedback(
            session_id=session_id,
            feedback_data=feedback_data.dict()
        )
        
        # 保存AI响应
        if response:
            await diagnosis_service.add_message(
                db=db,
                session_id=session_id,
                user_id=str(current_user.id),
                message_data=SessionMessageCreate(
                    content=response.content,
                    message_type="assistant"
                )
            )
        
        return {
            "message": "反馈处理成功",
            "response": response.content if response else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to process feedback", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="处理反馈失败"
        )


@router.post("/sessions/{session_id}/test")
async def test_diagnosis(
    session_id: str,
    request_data: StreamChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """测试诊断功能"""
    import time
    try:
        logger.info(f"Test diagnosis request for session {session_id}: {request_data.message}")
        
        # 验证会话存在
        session = await diagnosis_service.get_session(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id)
        )
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail="会话不存在"
            )
        
        # 简单返回测试响应
        return {
            "status": "success",
            "message": f"收到消息: {request_data.message}",
            "session_id": session_id,
            "timestamp": time.time()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Test diagnosis failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"测试失败: {str(e)}"
        )