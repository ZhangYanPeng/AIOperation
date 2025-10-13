# 实时通信与WebSocket管理

<cite>
**Referenced Files in This Document**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py)
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py)
- [api/diagnosis.py](file://api/diagnosis.py)
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts)
- [backend/app/api/v1/diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [backend/app/services/llm/knowledge_driven_parser.py](file://backend/app/services/llm/knowledge_driven_parser.py)
</cite>

## Table of Contents
1. [WebSocket连接管理](#websocket连接管理)
2. [诊断会话流式处理](#诊断会话流式处理)
3. [消息格式与事件类型](#消息格式与事件类型)
4. [前端交互示例](#前端交互示例)
5. [状态一致性保证](#状态一致性保证)

## WebSocket连接管理

`WebSocketConnectionManager`（在代码中为 `ConnectionManager`）负责维护客户端连接池、处理连接生命周期和实现消息广播机制。该管理器通过 `manager.py` 文件中的 `ConnectionManager` 类实现，提供了完整的连接管理功能。

```mermaid
classDiagram
class ConnectionManager {
+active_connections : Dict[str, List[WebSocket]]
+user_sessions : Dict[str, List[str]]
+connection_metadata : Dict[str, Dict[str, Any]]
+connect(websocket : WebSocket, session_id : str, user_id : str, connection_id : str) async
+disconnect(websocket : WebSocket, connection_id : str)
+send_json_message(data : Dict[str, Any], session_id : str) async
+broadcast_to_user(message : Dict[str, Any], user_id : str) async
+broadcast(message : Dict[str, Any]) async
+cleanup_inactive_connections() async
}
```

**Diagram sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L23-L215)

**Section sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L1-L215)

### 连接生命周期管理

`ConnectionManager` 类通过 `connect` 和 `disconnect` 方法处理连接的建立和断开。当客户端发起连接时，系统会接受连接请求，并将连接信息存储在 `active_connections` 字典中，同时更新 `user_sessions` 和 `connection_metadata` 以维护用户会话和连接元数据。

```mermaid
sequenceDiagram
participant Client as "前端客户端"
participant WebSocket as "WebSocket端点"
participant Manager as "ConnectionManager"
Client->>WebSocket : 发起WebSocket连接
WebSocket->>Manager : connect(websocket, session_id, user_id, connection_id)
Manager->>Manager : 接受连接并存储元数据
Manager-->>WebSocket : 连接建立成功
WebSocket-->>Client : WebSocket连接已建立
Client->>WebSocket : 发送诊断请求
WebSocket->>Manager : send_json_message(诊断请求, session_id)
Manager->>Manager : 验证会话并发送消息
Manager-->>WebSocket : 消息发送成功
WebSocket-->>Client : 诊断请求已接收
Client->>WebSocket : 断开连接
WebSocket->>Manager : disconnect(websocket, connection_id)
Manager->>Manager : 清理连接和会话信息
Manager-->>WebSocket : 连接已断开
WebSocket-->>Client : WebSocket连接已关闭
```

**Diagram sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L23-L94)

**Section sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L23-L94)

### 消息广播机制

`ConnectionManager` 提供了多种消息广播方法，包括 `send_json_message`、`broadcast_to_user` 和 `broadcast`。这些方法允许系统向特定会话、用户的所有会话或所有连接的客户端发送消息，实现了灵活的消息传递机制。

```mermaid
flowchart TD
Start([开始]) --> CheckSession["检查会话是否存在"]
CheckSession --> |存在| GetConnections["获取会话的所有连接"]
CheckSession --> |不存在| End([结束])
GetConnections --> LoopStart["遍历每个连接"]
LoopStart --> SendMessage["尝试发送JSON消息"]
SendMessage --> |成功| NextConnection["下一个连接"]
SendMessage --> |失败| RecordError["记录错误并标记断开连接"]
RecordError --> RemoveConnection["从会话中移除断开的连接"]
NextConnection --> |有更多连接| LoopStart
NextConnection --> |无更多连接| End
RemoveConnection --> |会话无连接| RemoveSession["从用户会话中移除会话"]
RemoveSession --> |用户无会话| RemoveUser["从用户会话映射中移除用户"]
RemoveUser --> End
```

**Diagram sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L125-L149)

**Section sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L125-L149)

## 诊断会话流式处理

`diagnosis.py` 文件中的 `websocket_diagnosis` 端点负责处理诊断会话的流式通信。该端点通过 `get_agent_coordinator` 获取协调器实例，并在WebSocket会话中流式传输诊断进度。

```mermaid
classDiagram
class AgentCoordinator {
+agents : Dict[str, BaseAgent]
+message_queue : asyncio.Queue
+session_contexts : Dict[str, Dict[str, Any]]
+stream_process_user_message(session_id : str, user_message : str, message_type : str, context : Optional[Dict[str, Any]]) async
+handle_feedback(session_id : str, feedback_data : Dict[str, Any]) async
}
class WebSocketDiagnosis {
+websocket_diagnosis(websocket : WebSocket, session_id : str, token : str)
+handle_diagnosis_request(websocket : WebSocket, session_id : str, content : str, context : Dict[str, Any], coordinator)
+handle_feedback(websocket : WebSocket, session_id : str, feedback_data : Dict[str, Any], coordinator)
}
WebSocketDiagnosis --> AgentCoordinator : "使用"
AgentCoordinator --> KnowledgeDrivenParser : "使用"
```

**Diagram sources**  
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L1-L464)

**Section sources**  
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L1-L464)

### 协调器实例获取

`get_agent_coordinator` 函数实现了单例模式，确保在整个应用中只有一个 `AgentCoordinator` 实例。该函数在 `coordinator.py` 文件中定义，通过全局变量 `_coordinator` 来管理协调器实例的生命周期。

```mermaid
sequenceDiagram
participant Client as "前端客户端"
participant WebSocket as "WebSocket端点"
participant Coordinator as "AgentCoordinator"
Client->>WebSocket : 发起诊断WebSocket连接
WebSocket->>Coordinator : get_agent_coordinator()
Coordinator->>Coordinator : 检查_coordinator是否为None
Coordinator-->>Coordinator : 是，创建新实例
Coordinator-->>WebSocket : 返回协调器实例
WebSocket->>Coordinator : stream_process_user_message(诊断请求)
Coordinator->>Coordinator : 流式处理诊断请求
Coordinator-->>WebSocket : 逐个发送处理结果
WebSocket-->>Client : 流式发送诊断进度
```

**Diagram sources**  
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L455-L460)

**Section sources**  
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L455-L460)

### 诊断进度流式传输

`stream_process_user_message` 方法实现了诊断进度的流式传输，通过生成器模式逐个发送 `thinking`、`token` 和 `next_step` 等事件类型。这种设计允许前端实时显示诊断过程，提供更好的用户体验。

```mermaid
flowchart TD
Start([开始]) --> Thinking1["发送思考状态: 正在分析问题..."]
Thinking1 --> UpdateContext["更新会话上下文"]
UpdateContext --> Thinking2["发送思考状态: 调用智能体处理..."]
Thinking2 --> GetDiagnosisAgent["获取诊断智能体"]
GetDiagnosisAgent --> |成功| StreamTokens["流式发送token"]
GetDiagnosisAgent --> |失败| SendError["发送错误消息"]
StreamTokens --> LoopStart["遍历每个token"]
LoopStart --> SendToken["发送token事件"]
SendToken --> SmallDelay["小延迟0.01秒"]
SmallDelay --> |有更多token| LoopStart
SmallDelay --> |无更多token| Thinking3["发送思考状态: 生成下一步建议..."]
Thinking3 --> GenerateNextStep["生成下一步建议"]
GenerateNextStep --> SendNextStep["发送next_step事件"]
SendNextStep --> Thinking4["发送思考状态: 分析完成"]
Thinking4 --> SendComplete["发送complete事件"]
SendComplete --> End([结束])
SendError --> End
```

**Diagram sources**  
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L115-L259)

**Section sources**  
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L115-L259)

## 消息格式与事件类型

WebSocket通信使用标准化的JSON消息格式，包含类型、数据、会话ID和时间戳等字段。系统定义了多种事件类型，用于表示不同的诊断状态和进度。

### 消息格式规范

```json
{
  "type": "event_type",
  "data": "event_data",
  "session_id": "session_123456",
  "timestamp": 1703123456.789
}
```

### 事件类型说明

| 事件类型 | 描述 | 数据结构 |
|--------|------|--------|
| `connection_established` | 连接建立成功 | `{ "message": "WebSocket连接已建立", "connection_id": "uuid" }` |
| `thinking` | 正在思考中 | `{ "status": "analyzing", "message": "正在分析问题...", "progress": 10 }` |
| `token` | 流式传输的token | `{ "token": "t", "is_complete": false }` |
| `next_step` | 下一步建议 | `{ "analysis": "分析结果", "step": {}, "confidence": 0.8 }` |
| `complete` | 处理完成 | `{ "message": "下一步建议生成完成" }` |
| `error` | 发生错误 | `{ "message": "处理失败: 错误详情" }` |
| `feedback_response` | 反馈处理结果 | `{ "content": "响应内容", "metadata": {} }` |

**Section sources**  
- [backend/app/api/websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [backend/agents/coordinator.py](file://backend/agents/coordinator.py#L115-L259)

## 前端交互示例

前端通过 `diagnosis.ts` 文件中的 `diagnosisService` 服务与后端WebSocket进行交互，实现了完整的诊断会话管理功能。

```mermaid
sequenceDiagram
participant Frontend as "前端应用"
participant DiagnosisService as "diagnosisService"
participant WebSocket as "WebSocket"
participant Backend as "后端服务"
Frontend->>DiagnosisService : createSession(问题描述)
DiagnosisService->>Backend : POST /diagnosis/sessions
Backend-->>DiagnosisService : 返回会话ID
DiagnosisService-->>Frontend : 创建会话成功
Frontend->>DiagnosisService : connectWebSocket(sessionId, onMessage)
DiagnosisService->>WebSocket : new WebSocket(wsUrl)
WebSocket->>Backend : WebSocket连接请求
Backend->>Backend : 验证token和会话
Backend-->>WebSocket : 连接建立成功
WebSocket-->>DiagnosisService : onmessage事件
DiagnosisService->>Frontend : 调用onMessage回调
Frontend->>Frontend : 更新UI显示连接状态
loop 流式诊断
Frontend->>DiagnosisService : streamChat(sessionId, 诊断请求)
DiagnosisService->>Backend : POST /diagnosis/sessions/{sessionId}/stream
Backend->>Backend : 处理诊断请求
Backend->>WebSocket : 发送thinking事件
WebSocket-->>DiagnosisService : onmessage
DiagnosisService->>Frontend : 调用onMessage
Frontend->>Frontend : 显示"正在思考..."
Backend->>WebSocket : 发送token事件
WebSocket-->>DiagnosisService : onmessage
DiagnosisService->>Frontend : 调用onMessage
Frontend->>Frontend : 逐个显示token
Backend->>WebSocket : 发送next_step事件
WebSocket-->>DiagnosisService : onmessage
DiagnosisService->>Frontend : 调用onMessage
Frontend->>Frontend : 显示下一步建议
end
Frontend->>DiagnosisService : 关闭WebSocket
DiagnosisService->>WebSocket : close()
WebSocket->>Backend : 断开连接
Backend->>Backend : 清理连接信息
Backend-->>WebSocket : 连接已关闭
```

**Diagram sources**  
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts#L1-L305)

**Section sources**  
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts#L1-L305)

### 认证与连接建立

前端在建立WebSocket连接前，会通过 `ensureAuthentication` 函数确保用户已认证。该函数会检查本地存储的访问令牌，如果不存在，则尝试创建默认用户并登录，确保连接能够成功建立。

```mermaid
flowchart TD
Start([开始]) --> CheckToken["检查本地存储的access_token"]
CheckToken --> |存在| UseToken["使用现有token"]
CheckToken --> |不存在| CreateDefaultUser["尝试创建默认用户"]
CreateDefaultUser --> |成功| Login["尝试登录"]
CreateDefaultUser --> |失败| Login["尝试登录"]
Login --> |成功| StoreTokens["存储access_token和refresh_token"]
Login --> |失败| ThrowError["抛出错误：请先登录系统"]
StoreTokens --> UseToken
UseToken --> BuildWsUrl["构建WebSocket URL"]
BuildWsUrl --> ConnectWs["建立WebSocket连接"]
ConnectWs --> End([结束])
```

**Section sources**  
- [frontend/src/services/diagnosis.ts](file://frontend/src/services/diagnosis.ts#L1-L305)

## 状态一致性保证

系统通过多种机制保证多客户端之间的状态一致性，包括会话ID管理、消息广播和上下文同步。

### 会话与连接管理

`ConnectionManager` 通过 `active_connections` 和 `user_sessions` 字典维护会话和连接的映射关系。当用户在多个设备上登录时，系统会将所有设备的连接都关联到同一个会话，确保状态一致性。

```mermaid
erDiagram
SESSION ||--o{ CONNECTION : "包含"
USER ||--o{ SESSION : "拥有"
USER ||--o{ CONNECTION : "建立"
SESSION {
string session_id PK
string user_id FK
datetime created_at
datetime updated_at
string status
}
CONNECTION {
string connection_id PK
string session_id FK
string user_id FK
datetime connected_at
string websocket_ref
}
USER {
string user_id PK
string username
string email
boolean is_active
}
```

**Diagram sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L23-L94)

**Section sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L23-L94)

### 消息广播与同步

当系统需要向用户的所有会话发送通知时，会使用 `broadcast_to_user` 方法。该方法会遍历用户的所有会话，并向每个会话的所有连接发送消息，确保所有设备都能接收到最新的状态更新。

```mermaid
sequenceDiagram
participant Admin as "管理员"
participant Backend as "后端服务"
participant UserDevice1 as "用户设备1"
participant UserDevice2 as "用户设备2"
Admin->>Backend : 发送广播消息
Backend->>Backend : 获取用户的所有会话
Backend->>Backend : 遍历每个会话
Backend->>UserDevice1 : 向会话1的所有连接发送消息
Backend->>UserDevice2 : 向会话2的所有连接发送消息
UserDevice1-->>UserDevice1 : 更新UI显示广播消息
UserDevice2-->>UserDevice2 : 更新UI显示广播消息
```

**Section sources**  
- [backend/app/api/websocket/manager.py](file://backend/app/api/websocket/manager.py#L151-L159)