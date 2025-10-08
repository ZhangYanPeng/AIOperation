"""
前端界面交互控制模块

该模块实现前端界面的交互控制功能，包括：
1. 自动/手动执行状态管理
2. 会话状态展示和控制
3. 执行进度监控
4. 用户交互界面组件
5. 实时状态更新
"""

import json
import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
from fastapi import WebSocket
from collections import defaultdict

logger = logging.getLogger(__name__)


class ExecutionMode(Enum):
    """执行模式枚举"""
    AUTO = "auto"           # 自动执行
    MANUAL = "manual"       # 手动执行
    SEMI_AUTO = "semi_auto" # 半自动执行
    STEP_BY_STEP = "step_by_step"  # 逐步执行


class SessionUIState(Enum):
    """会话UI状态枚举"""
    IDLE = "idle"               # 空闲状态
    PROCESSING = "processing"   # 处理中
    WAITING_USER = "waiting_user"  # 等待用户输入
    EXECUTING = "executing"     # 执行中
    COMPLETED = "completed"     # 已完成
    ERROR = "error"             # 错误状态
    PAUSED = "paused"          # 暂停状态


class ActionType(Enum):
    """操作类型枚举"""
    DIAGNOSIS = "diagnosis"     # 诊断操作
    EXECUTION = "execution"     # 执行操作
    KNOWLEDGE = "knowledge"     # 知识查询
    ANALYSIS = "analysis"       # 分析操作
    USER_INPUT = "user_input"   # 用户输入
    SYSTEM = "system"           # 系统操作


@dataclass
class UIAction:
    """UI操作定义"""
    action_id: str
    action_type: ActionType
    title: str
    description: str
    auto_executable: bool
    requires_confirmation: bool
    estimated_duration: int  # 预估执行时间（秒）
    parameters: Dict[str, Any]
    metadata: Dict[str, Any]


@dataclass
class ExecutionProgress:
    """执行进度"""
    action_id: str
    total_steps: int
    current_step: int
    step_name: str
    progress_percentage: float
    estimated_remaining_time: int
    status: str
    start_time: datetime
    last_update_time: datetime
    details: Dict[str, Any]


@dataclass
class UINotification:
    """UI通知"""
    notification_id: str
    notification_type: str  # info, warning, error, success
    title: str
    message: str
    timestamp: datetime
    persistent: bool
    actions: List[Dict[str, str]]  # 可用操作
    metadata: Dict[str, Any]


class SessionUIController:
    """会话UI控制器"""
    
    def __init__(self):
        self.sessions = {}  # session_id -> session_state
        self.websocket_connections = {}  # session_id -> [websockets]
        self.execution_queue = defaultdict(list)  # session_id -> [actions]
        self.progress_tracker = {}  # action_id -> progress
        self.notification_queue = defaultdict(list)  # session_id -> [notifications]
        self.ui_state_handlers = {}
        
    async def register_session(self, 
                              session_id: str, 
                              execution_mode: ExecutionMode = ExecutionMode.SEMI_AUTO,
                              websocket: WebSocket = None):
        """注册会话"""
        session_state = {
            "session_id": session_id,
            "execution_mode": execution_mode,
            "ui_state": SessionUIState.IDLE,
            "current_action": None,
            "pending_actions": [],
            "completed_actions": [],
            "user_preferences": {},
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "metadata": {}
        }
        
        self.sessions[session_id] = session_state
        
        if websocket:
            if session_id not in self.websocket_connections:
                self.websocket_connections[session_id] = []
            self.websocket_connections[session_id].append(websocket)
        
        # 发送初始状态
        await self._broadcast_state_update(session_id)
        
        logger.info(f"注册会话UI控制: {session_id}, 模式: {execution_mode.value}")
    
    async def unregister_session(self, session_id: str, websocket: WebSocket = None):
        """注销会话"""
        if websocket and session_id in self.websocket_connections:
            try:
                self.websocket_connections[session_id].remove(websocket)
                if not self.websocket_connections[session_id]:
                    del self.websocket_connections[session_id]
            except ValueError:
                pass
        
        # 如果没有活跃连接，可以清理会话状态
        if session_id not in self.websocket_connections:
            self.sessions.pop(session_id, None)
            self.execution_queue.pop(session_id, None)
            self.notification_queue.pop(session_id, None)
            
            logger.info(f"注销会话UI控制: {session_id}")
    
    async def add_action(self, session_id: str, action: UIAction):
        """添加操作到队列"""
        if session_id not in self.sessions:
            raise ValueError(f"会话不存在: {session_id}")
        
        session_state = self.sessions[session_id]
        session_state["pending_actions"].append(action)
        session_state["last_activity"] = datetime.now()
        
        # 根据执行模式决定是否自动执行
        if (session_state["execution_mode"] == ExecutionMode.AUTO and 
            action.auto_executable and 
            not action.requires_confirmation):
            await self._execute_action_automatically(session_id, action)
        else:
            # 发送通知等待用户确认
            await self._request_user_confirmation(session_id, action)
        
        await self._broadcast_state_update(session_id)
    
    async def _execute_action_automatically(self, session_id: str, action: UIAction):
        """自动执行操作"""
        try:
            session_state = self.sessions[session_id]
            session_state["ui_state"] = SessionUIState.EXECUTING
            session_state["current_action"] = action
            
            # 创建进度跟踪
            progress = ExecutionProgress(
                action_id=action.action_id,
                total_steps=5,  # 默认5步
                current_step=0,
                step_name="准备执行",
                progress_percentage=0.0,
                estimated_remaining_time=action.estimated_duration,
                status="starting",
                start_time=datetime.now(),
                last_update_time=datetime.now(),
                details={}
            )
            
            self.progress_tracker[action.action_id] = progress
            
            # 广播执行开始
            await self._broadcast_execution_start(session_id, action, progress)
            
            # 这里应该调用实际的执行逻辑
            # 目前使用模拟执行
            await self._simulate_action_execution(session_id, action)
            
        except Exception as e:
            logger.error(f"自动执行操作失败 {action.action_id}: {e}")
            await self._handle_execution_error(session_id, action, str(e))
    
    async def _simulate_action_execution(self, session_id: str, action: UIAction):
        """模拟操作执行（实际应用中替换为真实执行逻辑）"""
        progress = self.progress_tracker[action.action_id]
        
        steps = [
            ("初始化", 20),
            ("数据收集", 40),
            ("处理分析", 60),
            ("结果验证", 80),
            ("完成", 100)
        ]
        
        for i, (step_name, percentage) in enumerate(steps):
            progress.current_step = i + 1
            progress.step_name = step_name
            progress.progress_percentage = percentage
            progress.last_update_time = datetime.now()
            
            if percentage < 100:
                remaining_time = max(0, action.estimated_duration * (100 - percentage) // 100)
                progress.estimated_remaining_time = remaining_time
            else:
                progress.estimated_remaining_time = 0
                progress.status = \"completed\"
            
            # 广播进度更新
            await self._broadcast_progress_update(session_id, progress)
            
            # 模拟执行时间
            await asyncio.sleep(1)
        
        # 完成执行
        await self._complete_action_execution(session_id, action)
    
    async def _complete_action_execution(self, session_id: str, action: UIAction):
        \"\"\"完成操作执行\"\"\"
        session_state = self.sessions[session_id]
        
        # 移动到已完成列表
        if action in session_state[\"pending_actions\"]:
            session_state[\"pending_actions\"].remove(action)
        session_state[\"completed_actions\"].append(action)
        
        # 更新状态
        session_state[\"current_action\"] = None
        session_state[\"ui_state\"] = SessionUIState.IDLE
        session_state[\"last_activity\"] = datetime.now()
        
        # 清理进度跟踪
        self.progress_tracker.pop(action.action_id, None)
        
        # 发送完成通知
        notification = UINotification(
            notification_id=f\"completion_{action.action_id}_{datetime.now().timestamp()}\",
            notification_type=\"success\",
            title=\"操作完成\",
            message=f\"操作 '{action.title}' 已成功完成\",
            timestamp=datetime.now(),
            persistent=False,
            actions=[],
            metadata={\"action_id\": action.action_id}
        )
        
        await self._send_notification(session_id, notification)
        await self._broadcast_state_update(session_id)
        
        # 检查是否有待处理的操作
        await self._process_next_action(session_id)
    
    async def _process_next_action(self, session_id: str):
        \"\"\"处理下一个操作\"\"\"
        session_state = self.sessions[session_id]
        
        if (session_state[\"pending_actions\"] and 
            session_state[\"ui_state\"] == SessionUIState.IDLE):
            
            next_action = session_state[\"pending_actions\"][0]
            
            if (session_state[\"execution_mode\"] == ExecutionMode.AUTO and 
                next_action.auto_executable and 
                not next_action.requires_confirmation):
                await self._execute_action_automatically(session_id, next_action)
            else:
                await self._request_user_confirmation(session_id, next_action)
    
    async def _request_user_confirmation(self, session_id: str, action: UIAction):
        \"\"\"请求用户确认\"\"\"
        session_state = self.sessions[session_id]
        session_state[\"ui_state\"] = SessionUIState.WAITING_USER
        
        notification = UINotification(
            notification_id=f\"confirm_{action.action_id}_{datetime.now().timestamp()}\",
            notification_type=\"info\",
            title=\"确认执行\",
            message=f\"是否执行操作: {action.title}?\",
            timestamp=datetime.now(),
            persistent=True,
            actions=[
                {\"id\": \"confirm\", \"label\": \"确认\", \"action\": \"confirm_action\"},
                {\"id\": \"cancel\", \"label\": \"取消\", \"action\": \"cancel_action\"}
            ],
            metadata={\"action_id\": action.action_id}
        )
        
        await self._send_notification(session_id, notification)
        await self._broadcast_state_update(session_id)
    
    async def handle_user_response(self, session_id: str, response: Dict[str, Any]):
        \"\"\"处理用户响应\"\"\"
        if session_id not in self.sessions:
            return
        
        response_type = response.get(\"type\")
        action_id = response.get(\"action_id\")
        
        if response_type == \"confirm_action\":
            await self._confirm_action_execution(session_id, action_id)
        elif response_type == \"cancel_action\":
            await self._cancel_action_execution(session_id, action_id)
        elif response_type == \"pause_execution\":
            await self._pause_execution(session_id)
        elif response_type == \"resume_execution\":
            await self._resume_execution(session_id)
        elif response_type == \"change_mode\":
            new_mode = ExecutionMode(response.get(\"mode\", \"semi_auto\"))
            await self._change_execution_mode(session_id, new_mode)
    
    async def _confirm_action_execution(self, session_id: str, action_id: str):
        \"\"\"确认执行操作\"\"\"
        session_state = self.sessions[session_id]
        
        # 查找对应的操作
        target_action = None
        for action in session_state[\"pending_actions\"]:
            if action.action_id == action_id:
                target_action = action
                break
        
        if target_action:
            await self._execute_action_automatically(session_id, target_action)
    
    async def _cancel_action_execution(self, session_id: str, action_id: str):
        \"\"\"取消执行操作\"\"\"
        session_state = self.sessions[session_id]
        
        # 移除待执行的操作
        session_state[\"pending_actions\"] = [
            action for action in session_state[\"pending_actions\"]
            if action.action_id != action_id
        ]
        
        session_state[\"ui_state\"] = SessionUIState.IDLE
        
        notification = UINotification(
            notification_id=f\"cancel_{action_id}_{datetime.now().timestamp()}\",
            notification_type=\"warning\",
            title=\"操作已取消\",
            message=f\"操作 {action_id} 已被用户取消\",
            timestamp=datetime.now(),
            persistent=False,
            actions=[],
            metadata={\"action_id\": action_id}
        )
        
        await self._send_notification(session_id, notification)
        await self._broadcast_state_update(session_id)
        
        # 处理下一个操作
        await self._process_next_action(session_id)
    
    async def _change_execution_mode(self, session_id: str, new_mode: ExecutionMode):
        \"\"\"更改执行模式\"\"\"
        session_state = self.sessions[session_id]
        old_mode = session_state[\"execution_mode\"]
        session_state[\"execution_mode\"] = new_mode
        
        notification = UINotification(
            notification_id=f\"mode_change_{datetime.now().timestamp()}\",
            notification_type=\"info\",
            title=\"执行模式已更改\",
            message=f\"执行模式从 {old_mode.value} 更改为 {new_mode.value}\",
            timestamp=datetime.now(),
            persistent=False,
            actions=[],
            metadata={\"old_mode\": old_mode.value, \"new_mode\": new_mode.value}
        )
        
        await self._send_notification(session_id, notification)
        await self._broadcast_state_update(session_id)
    
    async def _handle_execution_error(self, session_id: str, action: UIAction, error_message: str):
        \"\"\"处理执行错误\"\"\"
        session_state = self.sessions[session_id]
        session_state[\"ui_state\"] = SessionUIState.ERROR
        session_state[\"current_action\"] = None
        
        # 清理进度跟踪
        self.progress_tracker.pop(action.action_id, None)
        
        notification = UINotification(
            notification_id=f\"error_{action.action_id}_{datetime.now().timestamp()}\",
            notification_type=\"error\",
            title=\"执行失败\",
            message=f\"操作 '{action.title}' 执行失败: {error_message}\",
            timestamp=datetime.now(),
            persistent=True,
            actions=[
                {\"id\": \"retry\", \"label\": \"重试\", \"action\": \"retry_action\"},
                {\"id\": \"skip\", \"label\": \"跳过\", \"action\": \"skip_action\"}
            ],
            metadata={\"action_id\": action.action_id, \"error\": error_message}
        )
        
        await self._send_notification(session_id, notification)
        await self._broadcast_state_update(session_id)
    
    async def _send_notification(self, session_id: str, notification: UINotification):
        \"\"\"发送通知\"\"\"
        self.notification_queue[session_id].append(notification)
        
        message = {
            \"type\": \"notification\",
            \"data\": asdict(notification)
        }
        
        await self._broadcast_message(session_id, message)
    
    async def _broadcast_state_update(self, session_id: str):
        \"\"\"广播状态更新\"\"\"
        if session_id not in self.sessions:
            return
        
        session_state = self.sessions[session_id]
        
        message = {
            \"type\": \"state_update\",
            \"data\": {
                \"session_id\": session_id,
                \"execution_mode\": session_state[\"execution_mode\"].value,
                \"ui_state\": session_state[\"ui_state\"].value,
                \"current_action\": asdict(session_state[\"current_action\"]) if session_state[\"current_action\"] else None,
                \"pending_actions_count\": len(session_state[\"pending_actions\"]),
                \"completed_actions_count\": len(session_state[\"completed_actions\"]),
                \"last_activity\": session_state[\"last_activity\"].isoformat(),
                \"notifications_count\": len(self.notification_queue[session_id])
            }
        }
        
        await self._broadcast_message(session_id, message)
    
    async def _broadcast_execution_start(self, session_id: str, action: UIAction, progress: ExecutionProgress):
        \"\"\"广播执行开始\"\"\"
        message = {
            \"type\": \"execution_start\",
            \"data\": {
                \"action\": asdict(action),
                \"progress\": asdict(progress)
            }
        }
        
        await self._broadcast_message(session_id, message)
    
    async def _broadcast_progress_update(self, session_id: str, progress: ExecutionProgress):
        \"\"\"广播进度更新\"\"\"
        message = {
            \"type\": \"progress_update\",
            \"data\": asdict(progress)
        }
        
        await self._broadcast_message(session_id, message)
    
    async def _broadcast_message(self, session_id: str, message: Dict[str, Any]):
        \"\"\"广播消息到所有连接的WebSocket\"\"\"
        if session_id not in self.websocket_connections:
            return
        
        disconnected_sockets = []
        
        for websocket in self.websocket_connections[session_id]:
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False, default=str))
            except Exception as e:
                logger.warning(f\"WebSocket发送失败: {e}\")
                disconnected_sockets.append(websocket)
        
        # 清理断开的连接
        for websocket in disconnected_sockets:
            try:
                self.websocket_connections[session_id].remove(websocket)
            except ValueError:
                pass
    
    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        \"\"\"获取会话状态\"\"\"
        return self.sessions.get(session_id)
    
    def get_session_notifications(self, session_id: str) -> List[UINotification]:
        \"\"\"获取会话通知\"\"\"
        return self.notification_queue.get(session_id, [])
    
    def clear_notifications(self, session_id: str, notification_ids: List[str] = None):
        \"\"\"清理通知\"\"\"
        if session_id not in self.notification_queue:
            return
        
        if notification_ids:
            # 清理指定的通知
            self.notification_queue[session_id] = [
                notif for notif in self.notification_queue[session_id]
                if notif.notification_id not in notification_ids
            ]
        else:
            # 清理所有非持久化通知
            self.notification_queue[session_id] = [
                notif for notif in self.notification_queue[session_id]
                if notif.persistent
            ]


# 导出主要类
__all__ = [
    'SessionUIController',
    'UIAction',
    'ExecutionProgress',
    'UINotification',
    'ExecutionMode',
    'SessionUIState',
    'ActionType'
]