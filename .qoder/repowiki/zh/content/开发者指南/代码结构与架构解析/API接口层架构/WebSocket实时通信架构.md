# WebSocket实时通信架构

<cite>
**本文档引用文件**   
- [manager.py](file://backend/app/api/websocket/manager.py)
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py)
- [session_ui.py](file://backend/app/api/v1/session_ui.py)
- [ui_controller.py](file://backend/app/services/session/ui_controller.py)
- [ChatInterface.tsx](file://frontend/src/components/ChatInterface.tsx)
- [diagnosis.ts](file://frontend/src/services/diagnosis.ts)
</cite>

## 目录
1. [引言](#引言)
2. [连接管理器设计](#连接管理器设计)
3. [诊断会话状态管理](#诊断会话状态管理)
4. [实时诊断消息推送](#实时诊断消息推送)
5. [消息格式与通信协议](#消息格式与通信协议)
6. [心跳与异常处理](#心跳与异常处理)
7. [前端交互实现](#前端交互实现)
8. [性能优化与资源管理](#性能优化与资源管理)
9. [总结](#总结)

## 引言

WebSocket实时通信架构是运维智能诊断系统的核心组件，实现了服务端与客户端之间的低延迟双向通信。该架构支持诊断会话的实时状态同步、执行进度推送和用户交互响应，为智能诊断流程提供了实时性保障。系统通过连接管理器维护客户端连接池，结合会话状态控制器实现多客户端连接管理，确保诊断过程中的实时数据同步。

## 连接管理器设计

连接管理器采用三层数据结构维护WebSocket连接状态，包括会话连接映射、用户会话映射和连接元数据存储。会话连接映射以会话ID为键，存储该会话下所有活跃的WebSocket连接，支持多设备同时连接同一诊断会话。用户会话映射记录用户与会话的关联关系，便于实现用户级别的消息广播。连接元数据存储包含连接ID、会话ID、用户ID和连接时间等信息，为连接管理和监控提供数据支持。

```mermaid
classDiagram
class ConnectionManager {
+active_connections : Dict[str, List[WebSocket]]
+user_sessions : Dict[str, List[str]]
+connection_metadata : Dict[str, Dict[str, Any]]
+connect(websocket, session_id, user_id, connection_id) void
+disconnect(websocket, connection_id) void
+send_personal_message(message, session_id, message_type) void
+send_json_message(data, session_id) void
+broadcast_to_user(message, user_id) void
+broadcast(message) void
+get_session_connections(session_id) int
+get_user_sessions(user_id) List[str]
+get_total_connections() int
+get_active_sessions() List[str]
+is_session_active(session_id) bool
+cleanup_inactive_connections() void
}
```

**图示来源**
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L215)

**本节来源**
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L215)

## 诊断会话状态管理

诊断会话状态管理通过会话UI控制器实现，采用状态机模式管理会话生命周期。控制器维护会话状态、待处理操作队列、已完成操作列表和通知队列，支持自动、手动、半自动和逐步执行四种模式。当新操作添加到会话时，控制器根据当前执行模式决定是否自动执行或等待用户确认。执行过程中，控制器跟踪操作进度，实时更新执行步骤、进度百分比和预计剩余时间。

```mermaid
classDiagram
class SessionUIController {
+sessions : Dict[str, Dict]
+websocket_connections : Dict[str, List[WebSocket]]
+execution_queue : DefaultDict[str, List]
+progress_tracker : Dict[str, ExecutionProgress]
+notification_queue : DefaultDict[str, List]
+register_session(session_id, execution_mode, websocket) void
+unregister_session(session_id, websocket) void
+add_action(session_id, action) void
+handle_user_response(session_id, response) void
+get_session_state(session_id) Dict
+get_session_notifications(session_id) List
+clear_notifications(session_id, notification_ids) void
}
class UIAction {
+action_id : str
+action_type : ActionType
+title : str
+description : str
+auto_executable : bool
+requires_confirmation : bool
+estimated_duration : int
+parameters : Dict[str, Any]
+metadata : Dict[str, Any]
}
class ExecutionProgress {
+action_id : str
+total_steps : int
+current_step : int
+step_name : str
+progress_percentage : float
+estimated_remaining_time : int
+status : str
+start_time : datetime
+last_update_time : datetime
+details : Dict[str, Any]
}
class UINotification {
+notification_id : str
+notification_type : str
+title : str
+message : str
+timestamp : datetime
+persistent : bool
+actions : List[Dict[str, str]]
+metadata : Dict[str, Any]
}
SessionUIController --> UIAction : "包含"
SessionUIController --> ExecutionProgress : "跟踪"
SessionUIController --> UINotification : "发送"
```

**图示来源**
- [ui_controller.py](file://backend/app/services/session/ui_controller.py#L1-L537)

**本节来源**
- [ui_controller.py](file://backend/app/services/session/ui_controller.py#L1-L537)
- [session_ui.py](file://backend/app/api/v1/session_ui.py#L1-L498)

## 实时诊断消息推送

实时诊断消息推送机制通过WebSocket连接实现流式数据传输，支持诊断结果和执行进度的实时更新。当诊断请求到达时，系统启动流式处理流程，将诊断分析结果分块推送至客户端。执行进度更新通过进度跟踪器实现，模拟执行过程中定期广播进度更新消息，包括当前步骤名称、进度百分比和预计剩余时间。通知系统支持多种类型的通知，包括执行确认、执行完成、执行失败和模式变更，确保用户及时了解诊断过程中的关键事件。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant WebSocket as "WebSocket端点"
participant Coordinator as "协调器"
participant Controller as "UI控制器"
Client->>WebSocket : 建立连接(/diagnosis/{session_id})
WebSocket->>WebSocket : 验证token
WebSocket->>WebSocket : 调用manager.connect()
WebSocket->>Client : 发送连接确认
WebSocket->>WebSocket : 启动消息监听循环
loop 消息处理
Client->>WebSocket : 发送诊断请求
WebSocket->>WebSocket : 解析JSON消息
WebSocket->>WebSocket : 调用handle_diagnosis_request()
WebSocket->>Coordinator : 流式处理用户消息
Coordinator->>WebSocket : 返回诊断结果块
WebSocket->>WebSocket : 调用manager.send_json_message()
WebSocket->>Client : 推送诊断结果
end
WebSocket->>Controller : 广播执行开始
Controller->>Client : 更新执行状态
loop 执行进度更新
Controller->>Controller : 更新进度跟踪器
Controller->>Controller : 广播进度更新
Controller->>Client : 显示进度条
end
Controller->>Controller : 完成操作执行
Controller->>Controller : 发送完成通知
Controller->>Client : 显示完成消息
```

**图示来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [ui_controller.py](file://backend/app/services/session/ui_controller.py#L1-L537)

**本节来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [ui_controller.py](file://backend/app/services/session/ui_controller.py#L1-L537)

## 消息格式与通信协议

消息格式设计采用统一的JSON结构，包含类型、数据、会话ID和时间戳等字段。系统定义了多种消息类型，包括连接建立、诊断开始、反馈处理、进度更新、通知和错误等。诊断请求消息包含问题描述、环境信息和会话配置，反馈消息包含步骤ID和执行结果。服务端响应消息包含分析结果、下一步操作建议和执行状态。消息协议支持双向通信，客户端可发送用户响应、添加操作和请求状态更新，服务端实时推送诊断结果和状态变更。

```mermaid
erDiagram
MESSAGE {
string type PK
json data
string session_id FK
number timestamp
}
CONNECTION_ESTABLISHED {
string connection_id
string message
}
DIAGNOSIS_STARTED {
string message
}
FEEDBACK_PROCESSING {
string message
}
PROGRESS_UPDATE {
string action_id
number total_steps
number current_step
string step_name
number progress_percentage
number estimated_remaining_time
string status
}
NOTIFICATION {
string notification_id
string notification_type
string title
string message
timestamp timestamp
boolean persistent
json actions
json metadata
}
ERROR {
string message
}
MESSAGE ||--o{ CONNECTION_ESTABLISHED : "is"
MESSAGE ||--o{ DIAGNOSIS_STARTED : "is"
MESSAGE ||--o{ FEEDBACK_PROCESSING : "is"
MESSAGE ||--o{ PROGRESS_UPDATE : "is"
MESSAGE ||--o{ NOTIFICATION : "is"
MESSAGE ||--o{ ERROR : "is"
```

**图示来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [session_ui.py](file://backend/app/api/v1/session_ui.py#L1-L498)

**本节来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [session_ui.py](file://backend/app/api/v1/session_ui.py#L1-L498)

## 心跳与异常处理

心跳机制通过ping/pong消息实现，客户端定期发送ping消息，服务端立即响应pong消息，确保连接活跃性。连接管理器在消息处理过程中捕获WebSocket断开异常，执行连接清理操作。异常处理策略包括消息发送失败时的连接清理、JSON解析错误的错误消息发送，以及未处理异常的服务器内部错误响应。连接管理器还实现定期清理任务，每5分钟检查并清理超过1小时无活动的连接，防止资源泄漏。

```mermaid
flowchart TD
A[WebSocket连接建立] --> B{接收消息}
B --> C{消息类型}
C --> |ping| D[发送pong响应]
C --> |其他消息| E[处理消息]
E --> F{处理成功?}
F --> |是| G[继续监听]
F --> |否| H[发送错误消息]
H --> I[关闭连接]
B --> J{WebSocket断开?}
J --> |是| K[执行disconnect清理]
J --> |否| B
L[定时清理任务] --> M{连接超时?}
M --> |是| N[关闭连接并清理]
M --> |否| L
```

**图示来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L215)

**本节来源**
- [diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L1-L270)
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L215)

## 前端交互实现

前端交互实现基于React组件和WebSocket API，提供诊断会话的可视化界面。聊天界面组件管理消息列表、输入框和发送按钮，支持流式消息显示和打字机效果。诊断服务模块封装WebSocket连接和消息处理逻辑，提供会话管理、消息发送和状态更新的API。界面实时显示会话状态、执行进度和通知消息，支持用户确认操作执行、更改执行模式和清理通知。客户端实现自动重连机制，在连接断开后5秒自动重新连接，确保诊断过程的连续性。

```mermaid
graph TD
A[ChatInterface] --> B[消息列表]
A --> C[输入框]
A --> D[发送按钮]
A --> E[诊断服务]
E --> F[WebSocket连接]
E --> G[会话管理]
E --> H[消息发送]
E --> I[状态更新]
F --> J[消息处理器]
J --> K[更新消息列表]
J --> L[处理自动执行]
J --> M[处理执行反馈]
C --> N[输入验证]
D --> O[发送消息]
O --> E
P[UI控制器] --> Q[状态广播]
Q --> J
```

**图示来源**
- [ChatInterface.tsx](file://frontend/src/components/ChatInterface.tsx#L1-L799)
- [diagnosis.ts](file://frontend/src/services/diagnosis.ts#L1-L305)

**本节来源**
- [ChatInterface.tsx](file://frontend/src/components/ChatInterface.tsx#L1-L799)
- [diagnosis.ts](file://frontend/src/services/diagnosis.ts#L1-L305)

## 性能优化与资源管理

性能优化策略包括连接池管理、消息批处理和资源释放机制。连接管理器使用字典数据结构存储连接，确保O(1)时间复杂度的连接查找和操作。消息发送过程中，系统收集发送失败的连接并批量清理，减少异常处理开销。资源管理机制在会话无活跃连接时自动清理会话状态，释放内存资源。系统还实现连接超时清理任务，定期检查并关闭长时间无活动的连接，防止服务器资源耗尽。前端实现消息节流，避免过快的消息推送影响用户体验。

**本节来源**
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L215)
- [ui_controller.py](file://backend/app/services/session/ui_controller.py#L1-L537)

## 总结

WebSocket实时通信架构通过连接管理器、会话状态控制器和消息推送机制的协同工作，实现了诊断系统的低延迟双向通信。系统采用分层设计，分离连接管理、状态管理和消息处理逻辑，提高了代码的可维护性和可扩展性。消息格式设计统一规范，支持丰富的交互场景。心跳机制和异常处理策略确保了连接的稳定性和系统的可靠性。前端交互实现提供了友好的用户界面，支持实时诊断过程的可视化和控制。整体架构为智能诊断系统提供了坚实的基础，支持复杂的诊断流程和实时交互需求。