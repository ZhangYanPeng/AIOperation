"""
WebSocket诊断接口
实现实时诊断通信
"""
import json
import asyncio
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status, Query
from app.api.websocket.manager import manager
from app.api.v1.auth import get_current_user
from app.models.database import User, get_session
from app.core.security import verify_token
from app.core.logging import get_logger
from agents.coordinator import get_agent_coordinator
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()
logger = get_logger(__name__)


async def get_current_user_ws(
    token: str = Query(...),
    db: AsyncSession = Depends(get_session)
) -> User:
    """WebSocket认证"""
    user_id = verify_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的访问令牌"
        )
    
    from sqlalchemy import select
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用"
        )
    
    return user


@router.websocket("/diagnosis/{session_id}")
async def websocket_diagnosis(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
):
    """诊断WebSocket端点"""
    connection_id = str(uuid.uuid4())
    
    try:
        # 验证token
        user_id = verify_token(token)
        if not user_id:
            await websocket.close(code=1008, reason="无效的访问令牌")
            return
        
        # 建立连接
        await manager.connect(websocket, session_id, user_id, connection_id)
        
        # 发送连接确认
        await manager.send_json_message({
            "type": "connection_established",
            "message": "WebSocket连接已建立",
            "connection_id": connection_id
        }, session_id)
        
        # 获取智能体协调器
        coordinator = get_agent_coordinator()
        
        # 监听消息
        while True:
            try:
                # 接收客户端消息
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                message_type = message_data.get("type", "message")
                content = message_data.get("content", "")
                context = message_data.get("context", {})
                
                logger.info(
                    "WebSocket message received",
                    session_id=session_id,
                    user_id=user_id,
                    message_type=message_type
                )
                
                # 处理不同类型的消息
                if message_type == "diagnosis_request":
                    await handle_diagnosis_request(
                        websocket, session_id, content, context, coordinator
                    )
                elif message_type == "feedback":
                    await handle_feedback(
                        websocket, session_id, message_data.get("feedback", {}), coordinator
                    )
                elif message_type == "ping":
                    await manager.send_json_message({
                        "type": "pong",
                        "message": "pong"
                    }, session_id)
                else:
                    await manager.send_json_message({
                        "type": "error",
                        "message": f"未知的消息类型: {message_type}"
                    }, session_id)
                
            except WebSocketDisconnect:
                logger.info("WebSocket disconnected", session_id=session_id, user_id=user_id)
                break
            except json.JSONDecodeError:
                await manager.send_json_message({
                    "type": "error",
                    "message": "无效的JSON格式"
                }, session_id)
            except Exception as e:
                logger.error("WebSocket message processing error", error=str(e))
                await manager.send_json_message({
                    "type": "error",
                    "message": f"处理消息时发生错误: {str(e)}"
                }, session_id)
    
    except Exception as e:
        logger.error("WebSocket connection error", error=str(e))
        try:
            await websocket.close(code=1011, reason="服务器内部错误")
        except:
            pass
    
    finally:
        # 清理连接
        manager.disconnect(websocket, connection_id)


async def handle_diagnosis_request(
    websocket: WebSocket,
    session_id: str,
    content: str,
    context: Dict[str, Any],
    coordinator
):
    """处理诊断请求"""
    try:
        # 发送开始处理通知
        await manager.send_json_message({
            "type": "diagnosis_started",
            "message": "开始处理诊断请求..."
        }, session_id)
        
        # 流式处理诊断请求
        async for chunk in coordinator.stream_process_user_message(
            session_id=session_id,
            user_message=content,
            message_type="diagnosis_request",
            context=context
        ):
            await manager.send_json_message(chunk, session_id)
            
            # 小延迟以避免消息过快
            await asyncio.sleep(0.01)
        
    except Exception as e:
        logger.error("Diagnosis request handling error", error=str(e))
        await manager.send_json_message({
            "type": "error",
            "message": f"诊断处理失败: {str(e)}"
        }, session_id)


async def handle_feedback(
    websocket: WebSocket,
    session_id: str,
    feedback_data: Dict[str, Any],
    coordinator
):
    """处理执行反馈"""
    try:
        # 发送反馈处理通知
        await manager.send_json_message({
            "type": "feedback_processing",
            "message": "正在处理执行反馈..."
        }, session_id)
        
        # 处理反馈
        response = await coordinator.handle_feedback(session_id, feedback_data)
        
        # 发送反馈处理结果
        await manager.send_json_message({
            "type": "feedback_response",
            "content": response.content,
            "metadata": response.metadata
        }, session_id)
        
    except Exception as e:
        logger.error("Feedback handling error", error=str(e))
        await manager.send_json_message({
            "type": "error",
            "message": f"反馈处理失败: {str(e)}"
        }, session_id)


@router.get("/connections/status")
async def get_connections_status(
    current_user: User = Depends(get_current_user)
):
    """获取连接状态"""
    return {
        "total_connections": manager.get_total_connections(),
        "active_sessions": manager.get_active_sessions(),
        "user_sessions": manager.get_user_sessions(str(current_user.id))
    }


@router.post("/broadcast")
async def broadcast_message(
    message: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """广播消息（管理员功能）"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    
    await manager.broadcast({
        "type": "broadcast",
        "message": message.get("message", ""),
        "sender": current_user.username
    })
    
    return {"message": "广播消息已发送"}


@router.post("/sessions/{session_id}/notify")
async def notify_session(
    session_id: str,
    message: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """向特定会话发送通知"""
    await manager.send_json_message({
        "type": "notification",
        "message": message.get("message", ""),
        "sender": current_user.username
    }, session_id)
    
    return {"message": f"通知已发送到会话 {session_id}"}


# 定期清理任务
async def cleanup_task():
    """定期清理非活跃连接"""
    while True:
        try:
            await manager.cleanup_inactive_connections()
            await asyncio.sleep(300)  # 每5分钟清理一次
        except Exception as e:
            logger.error("Cleanup task error", error=str(e))
            await asyncio.sleep(60)  # 出错后1分钟后重试


# 启动清理任务
asyncio.create_task(cleanup_task())