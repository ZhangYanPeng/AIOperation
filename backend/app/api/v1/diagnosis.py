"""
诊断相关API路由
"""
import time
import sys
<<<<<<< HEAD
from typing import Optional, AsyncGenerator, Dict, Any
=======
from typing import Optional, AsyncGenerator
>>>>>>> f940991654d19faf55063af75fb704a4278907c8
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import get_session, User, SessionStatus, MessageType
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
            status=SessionStatus(status) if status else None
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
            status_code=500,
            detail="获取会话列表失败"
        )


@router.get("/test-ollama-stream")
async def test_ollama_stream():
    """直接测试Ollama流式响应的延迟问题"""
    from app.services.llm.ollama_client import get_ollama_client
    import time
    
    async def generate_test_stream():
        try:
            print("📝 OLLAMA TEST: Starting direct Ollama stream test")
            import sys
            sys.stdout.flush()
            
            start_time = time.time()
            
            # 直接调用Ollama客户端
            client = await get_ollama_client()
            
            print(f"📝 OLLAMA TEST: Client ready after {time.time() - start_time:.2f}s")
            sys.stdout.flush()
            
            # 简单的测试提示
            test_prompt = "说一句问候语"
            
            print(f"📝 OLLAMA TEST: Starting generation with prompt: {test_prompt}")
            sys.stdout.flush()
            
            generation_start = time.time()
            
            # 流式生成
            result = await client.generate(
                prompt=test_prompt,
                model="qwen2:7b",
                stream=True,
                temperature=0.1,
                max_tokens=50
            )
            
            print(f"📝 OLLAMA TEST: Generation call completed after {time.time() - generation_start:.2f}s")
            sys.stdout.flush()
            
            token_count = 0
            first_token_time = None
            
            async for chunk in result["response"]:
                token_count += 1
                current_time = time.time()
                
                if first_token_time is None:
                    first_token_time = current_time
                    print(f"🔥 OLLAMA TEST: FIRST TOKEN after {current_time - generation_start:.2f}s: '{chunk[:20]}...'")
                else:
                    print(f"🔥 OLLAMA TEST: Token #{token_count} after {current_time - generation_start:.2f}s: '{chunk[:20]}...'")
                
                sys.stdout.flush()
                
                # 发送SSE数据
                chunk_data = {
                    "type": "token",
                    "token": chunk,
                    "token_count": token_count,
                    "elapsed_time": current_time - generation_start,
                    "time_to_first_token": first_token_time - generation_start if first_token_time else None
                }
                
                yield f"data: {json.dumps(chunk_data, ensure_ascii=False)}\n\n"
            
            total_time = time.time() - generation_start
            print(f"📝 OLLAMA TEST: Stream completed! Total time: {total_time:.2f}s, Tokens: {token_count}")
            sys.stdout.flush()
            
            # 发送结束信号
            final_data = {
                "type": "complete",
                "total_tokens": token_count,
                "total_time": total_time,
                "time_to_first_token": first_token_time - generation_start if first_token_time else None,
                "message": "Ollama直接测试完成"
            }
            yield f"data: {json.dumps(final_data, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            error_msg = f"📝 OLLAMA TEST: Error: {str(e)}"
            print(error_msg)
            sys.stdout.flush()
            
            error_data = {
                "type": "error",
                "message": str(e),
                "error_type": type(e).__name__
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        generate_test_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
        }
    )


@router.get("/test-logs")
async def test_realtime_logs():
    """测试实时日志输出"""
    import sys
    import asyncio
    
    # 使用多种方式强制输出日志
    print("🔍 直接print: 开始实时日志测试")
    sys.stdout.flush()
    logger.info("🔍 structlog: 开始实时日志测试")
    sys.stdout.flush()
    
    for i in range(5):
        print(f"📝 直接print: 日志消息 #{i+1}")
        sys.stdout.flush()
        logger.info(f"📝 structlog: 日志消息 #{i+1}")
        sys.stdout.flush()
        # 强制刷新所有输出流
        sys.stderr.flush()
        await asyncio.sleep(0.1)  # 等待一点时间观察实时性
    
    print("✅ 直接print: 实时日志测试完成")
    sys.stdout.flush()
    logger.info("✅ structlog: 实时日志测试完成")
    sys.stdout.flush()
    
    return {
        "message": "日志测试完成，请查看后端控制台输出时机",
        "test_type": "realtime_logs",
        "timestamp": time.time(),
        "note": "应该同时看到print和structlog两种日志输出"
    }


@router.post("/sessions", response_model=DiagnosisSessionResponse)
async def create_diagnosis_session(
    session_data: DiagnosisSessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """创建新的诊断会话"""
    try:
        # 添加详细的调试日志
        print(f"📝 CREATE SESSION: Received request from user {current_user.id}")
        print(f"📝 CREATE SESSION: Request data: {session_data}")
        print(f"📝 CREATE SESSION: Problem description: '{session_data.problem_description}'")
        print(f"📝 CREATE SESSION: Initial context: {session_data.initial_context}")
        sys.stdout.flush()
        
        session = await diagnosis_service.create_session(
            db=db,
            user_id=str(current_user.id),
            session_data=session_data
        )
        
        print(f"📝 CREATE SESSION: Session created successfully with ID: {session.id}")
        sys.stdout.flush()
        
        logger.info(
            "Diagnosis session created",
            session_id=session.id,
            user_id=str(current_user.id)
        )
        
        return session
    except Exception as e:
        print(f"📝 CREATE SESSION: Error occurred: {str(e)}")
        print(f"📝 CREATE SESSION: Error type: {type(e).__name__}")
        sys.stdout.flush()
        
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


@router.get("/sessions/{session_id}/stream")
async def stream_diagnosis_chat_get(
    session_id: str,
    message: str = Query(..., description="用户消息"),
    message_type: str = Query("user", description="消息类型"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """流式诊断对话（GET版本，用于EventSource）"""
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
                content=message,
                message_type=MessageType.USER
            )
        )
        
        async def generate_stream():
            try:
                import sys
                print(f"💬 GET SSE: Starting stream for session {session_id}")
                sys.stdout.flush()
                
                logger.info(f"Starting GET stream diagnosis for session {session_id}")
                async for chunk in diagnosis_service.process_stream_diagnosis(
                    session_id=session_id,
                    user_message=message,
                    context={"timestamp": time.time()}
                ):
                    chunk_type = chunk.get('type', 'unknown')
                    print(f"💬 GET SSE: Yielding {chunk_type} chunk")
                    sys.stdout.flush()
                    
                    if chunk_type == 'token':
                        logger.info(f"GET SSE streaming token: {chunk.get('token', '')[:10]}...")
                    else:
                        logger.info(f"GET SSE yielding chunk: {chunk_type}")
                    
                    # 立即发送数据并强制刷新
                    data_line = f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    yield data_line
                    sys.stdout.flush()
                    
                # 发送结束信号
                print(f"💬 GET SSE: Stream completed for session {session_id}")
                sys.stdout.flush()
                logger.info("GET SSE stream diagnosis completed")
                yield "data: [DONE]\n\n"
            except Exception as e:
                print(f"💬 GET SSE: Stream error: {str(e)}")
                sys.stdout.flush()
                logger.error("GET SSE stream diagnosis error", error=str(e))
                error_chunk = {
                    "type": "error",
                    "message": f"处理失败: {str(e)}"
                }
                yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "*",
                "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to start GET stream diagnosis", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动流式诊断失败"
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
        
        # 保存用户消息（临时将execution_result映射为execution）
        message_type_for_db = request_data.message_type
        if message_type_for_db == "execution_result":
            message_type_for_db = "execution"  # 临时映射到现有类型
        
        await diagnosis_service.add_message(
            db=db,
            session_id=session_id,
            user_id=str(current_user.id),
            message_data=SessionMessageCreate(
                content=request_data.message,
                message_type=MessageType(message_type_for_db)
            )
        )
        
        async def generate_stream():
            try:
                import sys
                import asyncio
                
                # 强制立即输出测试
                print(f"🚀 POST SSE: Starting stream for session {session_id}")
                sys.stdout.flush()
                sys.stderr.flush()
                
                logger.info(f"Starting POST stream diagnosis for session {session_id}")
                
                # 立即发送开始信号
                start_chunk = {
                    "type": "thinking",
                    "message": "智能体开始处理...",
                    "status": "started"
                }
                print(f"🚀 POST SSE: Sending start chunk")
                sys.stdout.flush()
                yield f"data: {json.dumps(start_chunk, ensure_ascii=False)}\n\n"
                
                # 强制等待确保第一个chunk被发送
                await asyncio.sleep(0.1)
                
                chunk_count = 0
                async for chunk in diagnosis_service.process_stream_diagnosis(
                    session_id=session_id,
                    user_message=request_data.message,
                    context=request_data.context
                ):
                    chunk_count += 1
                    chunk_type = chunk.get('type', 'unknown')
                    
                    # 多重强制输出
                    print(f"🚀 POST SSE: Chunk #{chunk_count} - {chunk_type}")
                    sys.stdout.flush()
                    sys.stderr.flush()
                    
<<<<<<< HEAD
                    # 记录不同类型的chunk
                    if chunk_type == 'next_step':
                        print(f"🚀 POST SSE: Next step generated")
                        sys.stdout.flush()
                        logger.info(f"POST SSE next step generated")
                    elif chunk_type == 'thinking':
                        status = chunk.get('status', '')
                        print(f"🚀 POST SSE: Thinking status: {status}")
                        sys.stdout.flush()
                        logger.info(f"POST SSE thinking: {status}")
=======
                    if chunk_type == 'token':
                        token_preview = chunk.get('token', '')[:10]
                        print(f"🚀 POST SSE: Token content: '{token_preview}...'")
                        sys.stdout.flush()
                        logger.info(f"POST SSE streaming token: {token_preview}...")
>>>>>>> f940991654d19faf55063af75fb704a4278907c8
                    else:
                        logger.info(f"POST SSE yielding chunk: {chunk_type}")
                    
                    # 立即发送数据
                    data_line = f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    yield data_line
                    
                    # 强制刷新所有输出流
                    sys.stdout.flush()
                    sys.stderr.flush()
                    
                    # 强制yield控制权，避免缓冲
                    await asyncio.sleep(0)
                    
                # 发送结束信号
                print(f"🚀 POST SSE: Stream completed, total chunks: {chunk_count}")
                sys.stdout.flush()
                logger.info("POST SSE stream diagnosis completed")
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                print(f"🚀 POST SSE: Stream error: {str(e)}")
                sys.stdout.flush()
                logger.error("POST SSE stream diagnosis error", error=str(e))
                
                # 更详细的错误处理
                error_message = str(e)
                if 'ReadTimeout' in error_message or 'timeout' in error_message.lower():
                    error_message = f"未知错误：ReadTimeout"
                elif 'Connection' in error_message:
                    error_message = f"连接错误：{error_message}"
                else:
                    error_message = f"未知错误：{error_message}"
                
                error_chunk = {
                    "type": "error",
                    "message": f"处理失败: {error_message}"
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
                "Access-Control-Allow-Headers": "*",
                "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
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
                    message_type=MessageType.ASSISTANT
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
<<<<<<< HEAD
        )


@router.post("/sessions/{session_id}/execution-feedback")
async def process_execution_feedback_stream(
    session_id: str,
    execution_result: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """处理执行反馈并返回下一步 - 流式接口"""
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
        
        async def generate_feedback_stream():
            try:
                import sys
                import asyncio
                
                print(f"🚀 FEEDBACK SSE: Starting feedback processing for session {session_id}")
                sys.stdout.flush()
                
                logger.info(f"Starting feedback processing for session {session_id}")
                
                # 获取协调器并处理反馈
                from backend.agents.coordinator import get_agent_coordinator
                coordinator = get_agent_coordinator()
                
                chunk_count = 0
                async for chunk in coordinator.process_execution_feedback(
                    session_id=session_id,
                    execution_result=execution_result
                ):
                    chunk_count += 1
                    chunk_type = chunk.get('type', 'unknown')
                    
                    print(f"🚀 FEEDBACK SSE: Chunk #{chunk_count} - {chunk_type}")
                    sys.stdout.flush()
                    
                    logger.info(f"FEEDBACK SSE yielding chunk: {chunk_type}")
                    
                    # 立即发送数据
                    data_line = f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    yield data_line
                    
                    sys.stdout.flush()
                    await asyncio.sleep(0)
                    
                print(f"🚀 FEEDBACK SSE: Processing completed, total chunks: {chunk_count}")
                sys.stdout.flush()
                logger.info("FEEDBACK SSE processing completed")
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                print(f"🚀 FEEDBACK SSE: Processing error: {str(e)}")
                sys.stdout.flush()
                logger.error("FEEDBACK SSE processing error", error=str(e))
                
                error_chunk = {
                    "type": "error",
                    "message": f"处理执行反馈失败: {str(e)}"
                }
                yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
        
        return StreamingResponse(
            generate_feedback_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "*",
                "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to start feedback processing", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动反馈处理失败"
=======
>>>>>>> f940991654d19faf55063af75fb704a4278907c8
        )