# WebSocket实时通信API

<cite>
**Referenced Files in This Document**   
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py)
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py)
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts)
- [backend/app/models/database/diagnosis.py](file://backend/app/models/database/diagnosis.py)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py)
</cite>

## 目录
1. [WebSocket连接建立](#websocket连接建立)
2. [认证机制](#认证机制)
3. [消息格式与事件类型](#消息格式与事件类型)
4. [WebSocketManager连接池管理](#websocketmanager连接池管理)
5. [诊断进度推送实现](#诊断进度推送实现)
6. [心跳检测与重连策略](#心跳检测与重连策略)
7. [客户端示例代码](#客户端示例代码)
8. [服务端监控与限制](#服务端监控与限制)

## WebSocket连接建立

WebSocket API通过`/api/v1/ws/diagnosis/{session_id}`端点提供实时诊断通信功能。客户端通过该端点建立与服务端的持久化双向通信连接，实现诊断过程中的实时数据交互。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Server as "服务端"
Client->>Server : 连接请求(ws : //host : port/api/v1/ws/diagnosis/{session_id}?token=JWT)
Server->>Server : 验证JWT Token
alt 验证成功
Server->>Server : 建立WebSocket连接
Server->>Client : 发送connection_established消息
loop 持续通信
Client->>Server : 发送诊断请求
Server->>Client : 流式推送诊断进度
end
else 验证失败
Server->>Client : 关闭连接(code=1008)
end
```

**Diagram sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L50-L114)

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L50-L114)

## 认证机制

WebSocket连接采用JWT Token进行认证，确保通信的安全性和用户身份的合法性。认证流程在连接建立初期完成，通过查询参数传递JWT Token。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Auth as "认证服务"
Client->>Auth : 发起WebSocket连接
Auth->>Auth : 提取token查询参数
Auth->>Auth : 调用verify_token验证JWT
alt Token有效
Auth->>Auth : 查询用户信息
Auth->>Auth : 验证用户状态
Auth->>Client : 接受WebSocket连接
else Token无效
Auth->>Client : 关闭连接(code=1008)
end
```

**Diagram sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L60-L80)

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L60-L80)

## 消息格式与事件类型

WebSocket通信采用JSON格式的消息，包含统一的结构和多种事件类型，支持诊断过程中的各种交互场景。

### 消息格式规范

| 字段 | 类型 | 必需 | 描述 |
|------|------|------|------|
| type | string | 是 | 消息类型，标识事件类别 |
| data | object | 否 | 消息数据内容 |
| session_id | string | 是 | 会话ID，用于路由消息 |
| timestamp | number | 是 | 时间戳，用于消息排序 |

### 支持的事件类型

| 事件类型 | 描述 | 数据结构 |
|---------|------|---------|
| connection_established | 连接建立确认 | { "message": "WebSocket连接已建立", "connection_id": "uuid" } |
| diagnosis_update | 诊断进度更新 | { "status": "analyzing", "message": "正在分析问题...", "progress": 10 } |
| execution_status | 执行状态通知 | { "step_id": "step1", "status": "executing", "message": "正在执行操作..." } |
| system_message | 系统消息 | { "message": "系统通知内容" } |
| thinking | 思考状态 | { "status": "processing", "message": "调用智能体处理...", "progress": 30 } |
| next_step | 下一步建议 | { "analysis": "分析结果", "step": { "action": "检查网络" }, "confidence": 0.8 } |
| error | 错误通知 | { "message": "错误描述" } |
| ping/pong | 心跳检测 | { "message": "pong" } |

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L84-L114)
- [backend/app/models/database/diagnosis.py](file://backend/app/models/database/diagnosis.py#L18-L25)

## WebSocketManager连接池管理

WebSocketManager（ConnectionManager）负责管理所有活跃的WebSocket连接，实现连接池、广播消息和会话绑定功能。

### 连接池数据结构

```mermaid
classDiagram
class ConnectionManager {
+active_connections : Dict[str, List[WebSocket]]
+user_sessions : Dict[str, List[str]]
+connection_metadata : Dict[str, Dict[str, Any]]
+connect(websocket, session_id, user_id, connection_id) void
+disconnect(websocket, connection_id) void
+send_json_message(data, session_id) void
+broadcast_to_user(message, user_id) void
+broadcast(message) void
+get_total_connections() int
+get_active_sessions() List[str]
+cleanup_inactive_connections() void
}
```

**Diagram sources**
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L15-L211)

**Section sources**
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L15-L211)

### 核心管理功能

1. **连接管理**：维护`active_connections`字典，以`session_id`为键存储该会话的所有WebSocket连接
2. **用户会话映射**：通过`user_sessions`记录每个用户关联的所有会话ID
3. **元数据存储**：使用`connection_metadata`保存连接的详细信息，包括会话ID、用户ID和连接时间
4. **消息广播**：提供`broadcast_to_user`方法向用户的所有会话广播消息
5. **资源清理**：通过`cleanup_inactive_connections`定期清理超过1小时未活动的连接

## 诊断进度推送实现

诊断过程中，系统通过WebSocket实时推送诊断进度，结合diagnosis.py中的WebSocket处理器实现流式数据传输。

### 实时进度推送流程

```mermaid
sequenceDiagram
participant Client as "客户端"
participant WebSocket as "WebSocket处理器"
participant Coordinator as "智能体协调器"
Client->>WebSocket : 发送diagnosis_request
WebSocket->>WebSocket : 验证会话和用户权限
WebSocket->>WebSocket : 发送diagnosis_started通知
WebSocket->>Coordinator : 调用stream_process_user_message
loop 流式处理
Coordinator->>WebSocket : 逐个推送token消息
WebSocket->>Client : 发送token消息
Coordinator->>WebSocket : 推送thinking状态
WebSocket->>Client : 发送thinking消息
end
Coordinator->>WebSocket : 发送next_step建议
WebSocket->>Client : 发送next_step消息
Coordinator->>WebSocket : 发送complete通知
WebSocket->>Client : 发送complete消息
```

**Diagram sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L141-L173)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L270-L350)

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L141-L173)

### 处理器实现细节

1. **请求处理**：`handle_diagnosis_request`函数处理诊断请求，首先发送"diagnosis_started"通知
2. **流式处理**：调用`coordinator.stream_process_user_message`进行流式处理，逐个接收和转发token
3. **状态更新**：在处理过程中发送"thinking"状态消息，提供进度反馈
4. **结果推送**：最后发送"next_step"消息，包含完整的分析结果和下一步建议

## 心跳检测与重连策略

系统实现了完整的心跳检测和自动重连机制，确保连接的稳定性和异常断开后的状态恢复。

### 心跳检测机制

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Server as "服务端"
loop 心跳检测
Client->>Server : 发送ping消息
Server->>Client : 立即回复pong消息
Note over Client,Server : 每30秒一次
end
alt 连接异常断开
Server->>Server : 捕获WebSocketDisconnect异常
Server->>Server : 清理连接元数据
Server->>Server : 记录断开日志
end
```

**Diagram sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L100-L110)

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L100-L110)

### 异常处理与恢复

1. **异常捕获**：在消息处理循环中捕获`WebSocketDisconnect`异常
2. **资源清理**：调用`manager.disconnect`清理连接相关的所有数据结构
3. **日志记录**：记录连接断开的详细信息，包括会话ID和用户ID
4. **状态恢复**：客户端重新连接后，通过会话ID恢复诊断上下文

## 客户端示例代码

以下JavaScript代码展示了如何使用WebSocket API监听不同事件类型并更新UI。

```javascript
// 创建WebSocket连接
function connectWebSocket(sessionId) {
  const token = localStorage.getItem('access_token');
  const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/v1/ws/diagnosis/${sessionId}?token=${token}`;
  
  const ws = new WebSocket(wsUrl);
  
  // 监听消息
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      
      // 根据不同事件类型更新UI
      switch(data.type) {
        case 'connection_established':
          console.log('WebSocket连接已建立');
          updateConnectionStatus('connected');
          break;
          
        case 'thinking':
          updateProgress(data.progress);
          showThinkingIndicator(data.message);
          break;
          
        case 'next_step':
          displayNextStep(data.step, data.analysis);
          hideThinkingIndicator();
          break;
          
        case 'error':
          showError(data.message);
          hideThinkingIndicator();
          break;
          
        case 'diagnosis_started':
          showDiagnosticProgress();
          break;
          
        default:
          console.log('未知消息类型:', data.type);
      }
    } catch (error) {
      console.error('解析WebSocket消息失败:', error);
    }
  };
  
  ws.onerror = (error) => {
    console.error('WebSocket错误:', error);
    showConnectionError();
  };
  
  ws.onclose = (event) => {
    console.log('WebSocket连接关闭:', event.code, event.reason);
    handleConnectionClosed();
  };
  
  return ws;
}

// 发送诊断请求
function sendDiagnosisRequest(ws, content, context) {
  const message = {
    type: 'diagnosis_request',
    content: content,
    context: context
  };
  
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(message));
  }
}
```

**Section sources**
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts#L280-L305)

## 服务端监控与限制

系统提供了连接数限制和资源监控功能，确保服务的稳定性和可扩展性。

### 连接监控接口

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/v1/ws/connections/status` | GET | 获取连接状态信息 |
| `/api/v1/ws/broadcast` | POST | 广播消息（管理员权限） |
| `/api/v1/ws/sessions/{session_id}/notify` | POST | 向特定会话发送通知 |

### 监控指标

1. **总连接数**：通过`get_total_connections()`方法获取当前活跃连接总数
2. **活跃会话**：通过`get_active_sessions()`获取所有活跃会话ID列表
3. **用户会话**：通过`get_user_sessions(user_id)`获取特定用户的所有会话
4. **连接超时**：设置1小时超时，自动清理非活跃连接

**Section sources**
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L220-L260)
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L176-L185)