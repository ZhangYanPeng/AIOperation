"""
WebSocket API路由 - 支持前端界面实时交互

该模块实现WebSocket路由功能，包括：
1. 会话状态实时同步
2. 用户交互响应处理
3. 执行进度实时推送
4. 通知消息推送
5. 多客户端连接管理
"""

import json
import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.responses import HTMLResponse
import asyncio

from ..session.ui_controller import (
    SessionUIController, UIAction, ExecutionMode, 
    ActionType, UINotification, ExecutionProgress
)

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/api/v1/session", tags=["session-ui"])

# 全局UI控制器实例
ui_controller = SessionUIController()


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket连接端点"""
    await websocket.accept()
    
    try:
        # 注册会话
        await ui_controller.register_session(
            session_id=session_id, 
            execution_mode=ExecutionMode.SEMI_AUTO,
            websocket=websocket
        )
        
        logger.info(f"WebSocket连接建立: {session_id}")
        
        # 发送欢迎消息
        welcome_message = {
            "type": "connection_established",
            "data": {
                "session_id": session_id,
                "timestamp": str(asyncio.get_event_loop().time()),
                "message": "WebSocket连接已建立"
            }
        }
        await websocket.send_text(json.dumps(welcome_message, ensure_ascii=False))
        
        # 监听消息
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                await handle_websocket_message(session_id, message)
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket连接断开: {session_id}")
                break
            except Exception as e:
                logger.error(f"处理WebSocket消息失败 {session_id}: {e}")
                error_message = {
                    "type": "error",
                    "data": {
                        "error": str(e),
                        "message": "消息处理失败"
                    }
                }
                try:
                    await websocket.send_text(json.dumps(error_message, ensure_ascii=False))
                except:
                    break
                
    except Exception as e:
        logger.error(f"WebSocket连接处理失败 {session_id}: {e}")
    finally:
        # 注销会话
        await ui_controller.unregister_session(session_id, websocket)


async def handle_websocket_message(session_id: str, message: Dict[str, Any]):
    """处理WebSocket消息"""
    message_type = message.get("type")
    data = message.get("data", {})
    
    try:
        if message_type == "user_response":
            # 处理用户响应
            await ui_controller.handle_user_response(session_id, data)
            
        elif message_type == "add_action":
            # 添加新操作
            action = UIAction(
                action_id=data.get("action_id"),
                action_type=ActionType(data.get("action_type", "system")),
                title=data.get("title", ""),
                description=data.get("description", ""),
                auto_executable=data.get("auto_executable", True),
                requires_confirmation=data.get("requires_confirmation", False),
                estimated_duration=data.get("estimated_duration", 30),
                parameters=data.get("parameters", {}),
                metadata=data.get("metadata", {})
            )
            await ui_controller.add_action(session_id, action)
            
        elif message_type == "get_state":
            # 获取当前状态
            await ui_controller._broadcast_state_update(session_id)
            
        elif message_type == "clear_notifications":
            # 清理通知
            notification_ids = data.get("notification_ids")
            ui_controller.clear_notifications(session_id, notification_ids)
            
        elif message_type == "ping":
            # 心跳检测
            pong_message = {
                "type": "pong",
                "data": {"timestamp": str(asyncio.get_event_loop().time())}
            }
            # 这里不能直接发送，需要通过controller的广播机制
            await ui_controller._broadcast_message(session_id, pong_message)
            
        else:
            logger.warning(f"未知消息类型: {message_type}")
            
    except Exception as e:
        logger.error(f"处理消息失败 {message_type}: {e}")
        raise


@router.get("/ui/{session_id}")
async def get_session_ui(session_id: str):
    """获取会话UI页面"""
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>智能运维系统 - 会话控制</title>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .container {{ max-width: 1200px; margin: 0 auto; }}
            .header {{ background: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
            .section {{ margin-bottom: 20px; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
            .status {{ padding: 10px; border-radius: 5px; margin: 10px 0; }}
            .status.idle {{ background: #e7f5e7; }}
            .status.processing {{ background: #fff3cd; }}
            .status.error {{ background: #f8d7da; }}
            .status.completed {{ background: #d4edda; }}
            .button {{ padding: 10px 20px; margin: 5px; border: none; border-radius: 3px; cursor: pointer; }}
            .button.primary {{ background: #007bff; color: white; }}
            .button.success {{ background: #28a745; color: white; }}
            .button.danger {{ background: #dc3545; color: white; }}
            .button.warning {{ background: #ffc107; color: black; }}
            .progress {{ width: 100%; height: 20px; background: #f0f0f0; border-radius: 10px; margin: 10px 0; }}
            .progress-bar {{ height: 100%; background: #007bff; border-radius: 10px; transition: width 0.3s; }}
            .notification {{ padding: 15px; margin: 10px 0; border-radius: 5px; }}
            .notification.info {{ background: #d1ecf1; border: 1px solid #bee5eb; }}
            .notification.success {{ background: #d4edda; border: 1px solid #c3e6cb; }}
            .notification.warning {{ background: #fff3cd; border: 1px solid #ffeaa7; }}
            .notification.error {{ background: #f8d7da; border: 1px solid #f5c6cb; }}
            .log {{ background: #f8f9fa; padding: 10px; border-radius: 5px; height: 200px; overflow-y: auto; font-family: monospace; font-size: 12px; }}
            .actions {{ display: flex; gap: 10px; flex-wrap: wrap; }}
            #connectionStatus {{ padding: 5px 10px; border-radius: 3px; font-weight: bold; }}
            #connectionStatus.connected {{ background: #28a745; color: white; }}
            #connectionStatus.disconnected {{ background: #dc3545; color: white; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>智能运维系统 - 会话控制台</h1>
                <div>
                    <strong>会话ID:</strong> {session_id} | 
                    <strong>连接状态:</strong> <span id="connectionStatus" class="disconnected">未连接</span>
                </div>
            </div>
            
            <div class="section">
                <h3>会话状态</h3>
                <div id="sessionStatus" class="status idle">
                    状态: <span id="uiState">空闲</span> | 
                    执行模式: <span id="executionMode">半自动</span> | 
                    待处理操作: <span id="pendingActions">0</span> | 
                    已完成操作: <span id="completedActions">0</span>
                </div>
                
                <div class="actions">
                    <select id="modeSelect" class="button">
                        <option value="auto">自动执行</option>
                        <option value="manual">手动执行</option>
                        <option value="semi_auto" selected>半自动执行</option>
                        <option value="step_by_step">逐步执行</option>
                    </select>
                    <button class="button primary" onclick="changeMo
                    <button class="button success" onclick="testAction()">测试操作</button>
                    <button class="button warning" onclick="clearNotifications()">清理通知</button>
                </div>
            </div>
            
            <div class="section">
                <h3>当前执行</h3>
                <div id="currentExecution" style="display: none;">
                    <div>操作: <span id="currentActionTitle"></span></div>
                    <div>进度: <span id="currentProgress">0%</span></div>
                    <div class="progress">
                        <div id="progressBar" class="progress-bar" style="width: 0%"></div>
                    </div>
                    <div>当前步骤: <span id="currentStep"></span></div>
                    <div>预计剩余时间: <span id="remainingTime">0</span> 秒</div>
                </div>
                <div id="noExecution" style="display: block;">
                    当前没有执行中的操作
                </div>
            </div>
            
            <div class="section">
                <h3>通知消息</h3>
                <div id="notifications">
                    <div style="color: #666;">暂无通知</div>
                </div>
            </div>
            
            <div class="section">
                <h3>操作日志</h3>
                <div id="messageLog" class="log"></div>
            </div>
        </div>
        
        <script>
            let ws = null;
            let sessionId = '{session_id}';
            
            function connect() {{
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                const wsUrl = `${{protocol}}//${{window.location.host}}/api/v1/session/ws/${{sessionId}}`;
                
                ws = new WebSocket(wsUrl);
                
                ws.onopen = function(event) {{
                    document.getElementById('connectionStatus').textContent = '已连接';
                    document.getElementById('connectionStatus').className = 'connected';
                    addLog('WebSocket连接已建立');
                    
                    // 请求当前状态
                    sendMessage('get_state', {{}});
                }};
                
                ws.onmessage = function(event) {{
                    const message = JSON.parse(event.data);
                    handleMessage(message);
                }};
                
                ws.onclose = function(event) {{
                    document.getElementById('connectionStatus').textContent = '已断开';
                    document.getElementById('connectionStatus').className = 'disconnected';
                    addLog('WebSocket连接已断开');
                    
                    // 5秒后重连
                    setTimeout(connect, 5000);
                }};
                
                ws.onerror = function(error) {{
                    addLog('WebSocket错误: ' + error);
                }};
            }}
            
            function sendMessage(type, data) {{
                if (ws && ws.readyState === WebSocket.OPEN) {{
                    ws.send(JSON.stringify({{ type: type, data: data }}));
                }}
            }}
            
            function handleMessage(message) {{
                addLog('收到消息: ' + message.type);
                
                switch(message.type) {{
                    case 'state_update':
                        updateSessionState(message.data);
                        break;
                    case 'notification':
                        addNotification(message.data);
                        break;
                    case 'execution_start':
                        showCurrentExecution(message.data.action, message.data.progress);
                        break;
                    case 'progress_update':
                        updateProgress(message.data);
                        break;
                    case 'pong':
                        addLog('心跳响应');
                        break;
                    default:
                        addLog('未知消息类型: ' + message.type);
                }}
            }}
            
            function updateSessionState(data) {{
                document.getElementById('uiState').textContent = data.ui_state;
                document.getElementById('executionMode').textContent = data.execution_mode;
                document.getElementById('pendingActions').textContent = data.pending_actions_count;
                document.getElementById('completedActions').textContent = data.completed_actions_count;
                
                // 更新状态样式
                const statusElement = document.getElementById('sessionStatus');
                statusElement.className = 'status ' + data.ui_state;
                
                // 更新模式选择
                document.getElementById('modeSelect').value = data.execution_mode;
            }}
            
            function addNotification(notification) {{
                const container = document.getElementById('notifications');
                
                if (container.children.length === 1 && container.children[0].textContent === '暂无通知') {{
                    container.innerHTML = '';
                }}
                
                const notifElement = document.createElement('div');
                notifElement.className = 'notification ' + notification.notification_type;
                notifElement.innerHTML = `
                    <strong>${{notification.title}}</strong><br>
                    ${{notification.message}}<br>
                    <small>${{new Date(notification.timestamp).toLocaleString()}}</small>
                    ${{notification.actions.map(action => 
                        `<button class="button" onclick="handleNotificationAction('${{notification.notification_id}}', '${{action.action}}')">${{action.label}}</button>`
                    ).join('')}}
                `;
                
                container.appendChild(notifElement);
            }}
            
            function showCurrentExecution(action, progress) {{
                document.getElementById('currentExecution').style.display = 'block';
                document.getElementById('noExecution').style.display = 'none';
                document.getElementById('currentActionTitle').textContent = action.title;
                updateProgress(progress);
            }}
            
            function hideCurrentExecution() {{
                document.getElementById('currentExecution').style.display = 'none';
                document.getElementById('noExecution').style.display = 'block';
            }}
            
            function updateProgress(progress) {{
                document.getElementById('currentProgress').textContent = progress.progress_percentage.toFixed(1) + '%';
                document.getElementById('progressBar').style.width = progress.progress_percentage + '%';
                document.getElementById('currentStep').textContent = progress.step_name;
                document.getElementById('remainingTime').textContent = progress.estimated_remaining_time;
                
                if (progress.status === 'completed') {{
                    setTimeout(hideCurrentExecution, 2000);
                }}
            }}
            
            function handleNotificationAction(notificationId, action) {{
                sendMessage('user_response', {{
                    type: action,
                    notification_id: notificationId
                }});
            }}
            
            function changeMode() {{
                const newMode = document.getElementById('modeSelect').value;
                sendMessage('user_response', {{
                    type: 'change_mode',
                    mode: newMode
                }});
            }}
            
            function testAction() {{
                const actionId = 'test_' + Date.now();
                sendMessage('add_action', {{
                    action_id: actionId,
                    action_type: 'system',
                    title: '测试操作',
                    description: '这是一个测试操作',
                    auto_executable: true,
                    requires_confirmation: true,
                    estimated_duration: 10,
                    parameters: {{}},
                    metadata: {{}}
                }});
            }}
            
            function clearNotifications() {{
                sendMessage('clear_notifications', {{}});
                document.getElementById('notifications').innerHTML = '<div style="color: #666;">暂无通知</div>';
            }}
            
            function addLog(message) {{
                const log = document.getElementById('messageLog');
                const time = new Date().toLocaleTimeString();
                log.innerHTML += `[${{time}}] ${{message}}<br>`;
                log.scrollTop = log.scrollHeight;
            }}
            
            // 页面加载时连接WebSocket
            window.onload = function() {{
                connect();
                
                // 定时发送心跳
                setInterval(function() {{
                    sendMessage('ping', {{}});
                }}, 30000);
            }};
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/state/{session_id}")
async def get_session_state(session_id: str):
    """获取会话状态API"""
    state = ui_controller.get_session_state(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {
        "session_id": session_id,
        "execution_mode": state["execution_mode"].value,
        "ui_state": state["ui_state"].value,
        "current_action": state["current_action"],
        "pending_actions_count": len(state["pending_actions"]),
        "completed_actions_count": len(state["completed_actions"]),
        "last_activity": state["last_activity"].isoformat()
    }


@router.get("/notifications/{session_id}")
async def get_session_notifications(session_id: str):
    """获取会话通知API"""
    notifications = ui_controller.get_session_notifications(session_id)
    return {
        "session_id": session_id,
        "notifications": [
            {
                "notification_id": notif.notification_id,
                "notification_type": notif.notification_type,
                "title": notif.title,
                "message": notif.message,
                "timestamp": notif.timestamp.isoformat(),
                "persistent": notif.persistent,
                "actions": notif.actions,
                "metadata": notif.metadata
            }
            for notif in notifications
        ]
    }


@router.post("/action/{session_id}")
async def add_session_action(session_id: str, action_data: Dict[str, Any]):
    """添加会话操作API"""
    try:
        action = UIAction(
            action_id=action_data.get("action_id", f"action_{asyncio.get_event_loop().time()}"),
            action_type=ActionType(action_data.get("action_type", "system")),
            title=action_data.get("title", ""),
            description=action_data.get("description", ""),
            auto_executable=action_data.get("auto_executable", True),
            requires_confirmation=action_data.get("requires_confirmation", False),
            estimated_duration=action_data.get("estimated_duration", 30),
            parameters=action_data.get("parameters", {}),
            metadata=action_data.get("metadata", {})
        )
        
        await ui_controller.add_action(session_id, action)
        return {"status": "success", "message": "操作已添加"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/response/{session_id}")
async def handle_session_response(session_id: str, response_data: Dict[str, Any]):
    """处理会话响应API"""
    try:
        await ui_controller.handle_user_response(session_id, response_data)
        return {"status": "success", "message": "响应已处理"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# 导出路由器
__all__ = ["router", "ui_controller"]