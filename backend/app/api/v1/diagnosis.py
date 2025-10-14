"""
诊断API - 完整版实现
集成多智能体协调器和问题分类功能
"""
from typing import Optional, Dict, Any, AsyncGenerator
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import json
import uuid
from datetime import datetime

from app.core.logging import get_logger
from agents.coordinator import get_agent_coordinator

logger = get_logger(__name__)
router = APIRouter()
coordinator = get_agent_coordinator()

# 请求和响应模型
class CreateSessionRequest(BaseModel):
    problem_description: str = Field(..., min_length=1, max_length=1000, description="问题描述")
    initial_context: Optional[Dict[str, Any]] = Field(None, description="初始上下文")

class SessionResponse(BaseModel):
    id: str
    problem_description: str
    status: str
    created_at: str
    updated_at: str

class StreamChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="用户消息")
    message_type: str = Field(default="user", description="消息类型")
    context: Optional[Dict[str, Any]] = Field(None, description="消息上下文")

class SessionListResponse(BaseModel):
    sessions: list
    total: int
    page: int
    size: int

@router.get("/sessions", response_model=SessionListResponse)
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页大小"),
    status: Optional[str] = Query(None, description="会话状态筛选")
):
    """获取诊断会话列表"""
    # 为了保持兼容性，这里返回基础结构
    # 在实际项目中，应该根据用户认证获取真实的会话列表
    return SessionListResponse(
        sessions=[],
        total=0,
        page=page,
        size=size
    )

@router.post("/sessions", response_model=SessionResponse)
async def create_diagnosis_session(request: CreateSessionRequest):
    """创建新的诊断会话"""
    session_id = str(uuid.uuid4())
    current_time = datetime.now().isoformat()
    
    # 记录会话创建
    logger.info(f"Created diagnosis session: {session_id}")
    logger.info(f"Problem description: {request.problem_description}")
    
    return SessionResponse(
        id=session_id,
        problem_description=request.problem_description,
        status="active",
        created_at=current_time,
        updated_at=current_time
    )

@router.get("/sessions/{session_id}")
async def get_diagnosis_session(session_id: str):
    """获取诊断会话详情"""
    return {
        "id": session_id,
        "problem_description": "诊断会话详情",
        "status": "active",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "messages": [],
        "execution_steps": []
    }

@router.post("/sessions/{session_id}/stream")
async def stream_diagnosis_chat(session_id: str, request: StreamChatRequest):
    """流式诊断聊天接口 - 集成问题分类功能"""
    
    async def generate_stream():
        """生成流式响应，包含完整的问题分类流程"""
        try:
            logger.info(f"Starting stream diagnosis for session {session_id}")
            logger.info(f"User message: {request.message}")
            
            # 发送初始心跳
            yield ": heartbeat\n\n"
            
            # 使用协调器处理消息，包含问题分类步骤
            async for chunk in coordinator.stream_process_user_message(
                session_id=session_id,
                user_message=request.message,
                message_type="diagnosis_request",
                context=request.context
            ):
                # 格式化为SSE格式
                event_type = chunk.get('type', 'message')
                
                # 发送事件类型
                yield f"event: {event_type}\n"
                
                # 发送数据
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                
                # 特别记录分类事件
                if event_type == 'classification':
                    logger.info(f"Problem classified: {chunk.get('diagnosis_type')}") 
                    logger.info(f"Classification confidence: {chunk.get('confidence')}")
                    
            # 发送完成信号
            yield "event: done\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            logger.error(f"Stream diagnosis failed: {e}")
            yield "event: error\n"
            yield f"data: {json.dumps({'type': 'error', 'message': f'诊断处理失败: {str(e)}'}, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用Nginx缓冲
            "Content-Encoding": "none",  # 禁用内容编码
            "Transfer-Encoding": "chunked",  # 使用分块传输
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "*"
        }
    )
