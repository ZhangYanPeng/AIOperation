from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
from datetime import datetime
from typing import Dict
import asyncio

router = APIRouter()

# 存储活跃的 WebSocket 连接
active_connections: Dict[str, WebSocket] = {}


@router.websocket("/ws/diagnosis/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket 诊断连接"""
    
    await websocket.accept()
    active_connections[session_id] = websocket
    
    try:
        # 发送欢迎消息
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "session_id": session_id,
            "message": "WebSocket 连接已建立",
            "timestamp": datetime.now().isoformat()
        }))
        
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # 处理不同类型的消息
            if message.get("type") == "user_input":
                await handle_user_input(websocket, session_id, message)
            elif message.get("type") == "execution_result":
                await handle_execution_result(websocket, session_id, message)
            elif message.get("type") == "ping":
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                }))
                
    except WebSocketDisconnect:
        # 清理连接
        if session_id in active_connections:
            del active_connections[session_id]
        print(f"WebSocket 连接断开: {session_id}")
    except Exception as e:
        print(f"WebSocket 错误: {e}")
        if session_id in active_connections:
            del active_connections[session_id]


async def handle_user_input(websocket: WebSocket, session_id: str, message: dict):
    """处理用户输入"""
    
    # 发送思考状态
    await websocket.send_text(json.dumps({
        "type": "thinking",
        "session_id": session_id,
        "data": {
            "status": "analyzing",
            "message": "正在分析您的问题...",
            "progress": 10
        },
        "timestamp": datetime.now().isoformat()
    }))
    
    # 模拟处理延迟
    await asyncio.sleep(2)
    
    # 发送响应
    await websocket.send_text(json.dumps({
        "type": "system_response",
        "session_id": session_id,
        "data": {
            "content": f"收到您的问题：{message.get('content', '')}，正在制定解决方案...",
            "suggestions": [
                "检查系统资源使用情况",
                "查看相关日志文件",
                "分析进程状态"
            ]
        },
        "timestamp": datetime.now().isoformat()
    }))


async def handle_execution_result(websocket: WebSocket, session_id: str, message: dict):
    """处理执行结果"""
    
    result = message.get("result", {})
    
    # 发送分析状态
    await websocket.send_text(json.dumps({
        "type": "execution_progress",
        "session_id": session_id,
        "data": {
            "step_id": message.get("step_id"),
            "status": "analyzing_result",
            "message": "正在分析执行结果...",
            "progress": 80
        },
        "timestamp": datetime.now().isoformat()
    }))
    
    await asyncio.sleep(1)
    
    # 发送分析结果
    await websocket.send_text(json.dumps({
        "type": "analysis_complete",
        "session_id": session_id,
        "data": {
            "step_id": message.get("step_id"),
            "analysis": "执行结果分析完成",
            "next_actions": [
                "根据结果调整策略",
                "继续下一步诊断"
            ]
        },
        "timestamp": datetime.now().isoformat()
    }))


async def broadcast_to_session(session_id: str, message: dict):
    """向特定会话广播消息"""
    if session_id in active_connections:
        try:
            await active_connections[session_id].send_text(json.dumps(message))
        except Exception as e:
            print(f"广播消息失败: {e}")
            # 清理无效连接
            del active_connections[session_id]


@router.get("/ws/sessions")
async def get_active_sessions():
    """获取活跃的 WebSocket 会话"""
    return {
        "active_sessions": list(active_connections.keys()),
        "total_count": len(active_connections)
    }