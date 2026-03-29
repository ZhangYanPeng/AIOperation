"""
WebSocket连接管理器
"""
import json
import asyncio
from typing import Dict, List, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from app.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 活跃连接: {session_id: [websockets]}
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # 用户连接映射: {user_id: [session_ids]}
        self.user_sessions: Dict[str, List[str]] = {}
        # 连接元数据: {connection_id: metadata}
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
    
    async def connect(
        self, 
        websocket: WebSocket, 
        session_id: str, 
        user_id: str,
        connection_id: str
    ):
        """建立连接"""
        await websocket.accept()
        
        # 添加到活跃连接
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)
        
        # 添加用户会话映射
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = []
        if session_id not in self.user_sessions[user_id]:
            self.user_sessions[user_id].append(session_id)
        
        # 保存连接元数据
        self.connection_metadata[connection_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "websocket": websocket,
            "connected_at": asyncio.get_event_loop().time()
        }
        
        logger.info(
            "WebSocket connected",
            session_id=session_id,
            user_id=user_id,
            connection_id=connection_id,
            total_connections=self.get_total_connections()
        )
    
    def disconnect(self, websocket: WebSocket, connection_id: str):
        """断开连接"""
        if connection_id in self.connection_metadata:
            metadata = self.connection_metadata[connection_id]
            session_id = metadata["session_id"]
            user_id = metadata["user_id"]
            
            # 从活跃连接中移除
            if session_id in self.active_connections:
                if websocket in self.active_connections[session_id]:
                    self.active_connections[session_id].remove(websocket)
                
                # 如果会话没有连接了，移除会话
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
                    
                    # 从用户会话中移除
                    if user_id in self.user_sessions:
                        if session_id in self.user_sessions[user_id]:
                            self.user_sessions[user_id].remove(session_id)
                        
                        # 如果用户没有会话了，移除用户
                        if not self.user_sessions[user_id]:
                            del self.user_sessions[user_id]
            
            # 移除连接元数据
            del self.connection_metadata[connection_id]
            
            logger.info(
                "WebSocket disconnected",
                session_id=session_id,
                user_id=user_id,
                connection_id=connection_id,
                total_connections=self.get_total_connections()
            )
    
    async def send_personal_message(
        self, 
        message: str, 
        session_id: str,
        message_type: str = "message"
    ):
        """发送个人消息到特定会话"""
        if session_id in self.active_connections:
            message_data = {
                "type": message_type,
                "data": message,
                "session_id": session_id,
                "timestamp": asyncio.get_event_loop().time()
            }
            
            # 发送给该会话的所有连接
            disconnected_connections = []
            for websocket in self.active_connections[session_id]:
                try:
                    await websocket.send_text(json.dumps(message_data))
                except Exception as e:
                    logger.error("Failed to send message", error=str(e))
                    disconnected_connections.append(websocket)
            
            # 清理断开的连接
            for websocket in disconnected_connections:
                if websocket in self.active_connections[session_id]:
                    self.active_connections[session_id].remove(websocket)
    
    async def send_json_message(
        self, 
        data: Dict[str, Any], 
        session_id: str
    ):
        """发送JSON消息到特定会话"""
        if session_id in self.active_connections:
            message_data = {
                **data,
                "session_id": session_id,
                "timestamp": asyncio.get_event_loop().time()
            }
            
            disconnected_connections = []
            for websocket in self.active_connections[session_id]:
                try:
                    await websocket.send_text(json.dumps(message_data))
                except Exception as e:
                    logger.error("Failed to send JSON message", error=str(e))
                    disconnected_connections.append(websocket)
            
            # 清理断开的连接
            for websocket in disconnected_connections:
                if websocket in self.active_connections[session_id]:
                    self.active_connections[session_id].remove(websocket)
    
    async def broadcast_to_user(
        self, 
        message: Dict[str, Any], 
        user_id: str
    ):
        """广播消息给用户的所有会话"""
        if user_id in self.user_sessions:
            for session_id in self.user_sessions[user_id]:
                await self.send_json_message(message, session_id)
    
    async def broadcast(self, message: Dict[str, Any]):
        """广播消息给所有连接"""
        for session_id in self.active_connections:
            await self.send_json_message(message, session_id)
    
    def get_session_connections(self, session_id: str) -> int:
        """获取会话连接数"""
        if session_id in self.active_connections:
            return len(self.active_connections[session_id])
        return 0
    
    def get_user_sessions(self, user_id: str) -> List[str]:
        """获取用户的会话列表"""
        return self.user_sessions.get(user_id, [])
    
    def get_total_connections(self) -> int:
        """获取总连接数"""
        total = 0
        for connections in self.active_connections.values():
            total += len(connections)
        return total
    
    def get_active_sessions(self) -> List[str]:
        """获取活跃会话列表"""
        return list(self.active_connections.keys())
    
    def is_session_active(self, session_id: str) -> bool:
        """检查会话是否活跃"""
        return session_id in self.active_connections and len(self.active_connections[session_id]) > 0
    
    async def cleanup_inactive_connections(self):
        """清理非活跃连接"""
        current_time = asyncio.get_event_loop().time()
        timeout = 3600  # 1小时超时
        
        expired_connections = []
        for connection_id, metadata in self.connection_metadata.items():
            if current_time - metadata["connected_at"] > timeout:
                expired_connections.append(connection_id)
        
        for connection_id in expired_connections:
            metadata = self.connection_metadata[connection_id]
            websocket = metadata["websocket"]
            try:
                await websocket.close()
            except:
                pass
            self.disconnect(websocket, connection_id)
        
        if expired_connections:
            logger.info("Cleaned up expired connections", count=len(expired_connections))


# 全局连接管理器实例
manager = ConnectionManager()