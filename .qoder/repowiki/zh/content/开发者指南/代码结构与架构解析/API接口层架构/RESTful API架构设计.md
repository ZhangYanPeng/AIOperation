# RESTful API架构设计

<cite>
**本文档引用的文件**   
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [execution.py](file://backend/app/api/v1/execution.py)
- [knowledge.py](file://backend/app/api/v1/knowledge.py)
- [session_management.py](file://backend/app/api/v1/session_management.py)
- [auth.py](file://backend/app/api/v1/auth.py)
- [rate_limit.py](file://backend/app/middleware/rate_limit.py)
- [diagnosis.py](file://backend/app/models/schemas/diagnosis.py)
- [auth.py](file://backend/app/models/schemas/auth.py)
- [vector_service.py](file://backend/app/services/vector/vector_service.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)
</cite>

## 目录
1. [API版本控制与路由组织](#api版本控制与路由组织)
2. [诊断接口设计与参数校验](#诊断接口设计与参数校验)
3. [命令执行接口设计模式](#命令执行接口设计模式)
4. [知识检索API分页与过滤](#知识检索api分页与过滤)
5. [会话生命周期管理](#会话生命周期管理)
6. [Pydantic模型与数据验证](#pydantic模型与数据验证)
7. [HTTP状态码与响应规范](#http状态码与响应规范)
8. [中间件集成与安全控制](#中间件集成与安全控制)
9. [典型调用示例](#典型调用示例)

## API版本控制与路由组织

系统采用基于URL路径的API版本控制策略，所有v1版本的接口均通过`/api/v1/`前缀进行组织。该策略确保了API的向后兼容性，并为未来版本迭代提供了清晰的升级路径。路由设计遵循RESTful原则，使用名词复数形式表示资源集合，通过HTTP方法区分操作类型。

```mermaid
graph TB
subgraph "API版本 v1"
A[/api/v1/auth] --> |POST| B[用户登录]
A --> |POST| C[用户注册]
A --> |GET| D[获取用户信息]
E[/api/v1/diagnosis] --> |GET| F[获取会话列表]
E --> |POST| G[创建诊断会话]
E --> |POST| H[流式诊断对话]
I[/api/v1/execution] --> |POST| J[执行命令]
I --> |POST| K[批量执行]
I --> |GET| L[获取执行历史]
M[/api/v1/knowledge] --> |POST| N[知识搜索]
M --> |GET| O[获取文档列表]
M --> |POST| P[上传文档]
Q[/api/v1/sessions] --> |POST| R[创建会话]
Q --> |GET| S[获取会话详情]
Q --> |PUT| T[更新会话状态]
end
```

**图源**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L291-L301)
- [execution.py](file://backend/app/api/v1/execution.py#L312-L320)
- [knowledge.py](file://backend/app/api/v1/knowledge.py#L302-L311)
- [session_management.py](file://backend/app/api/v1/session_management.py#L321-L329)
- [auth.py](file://backend/app/api/v1/auth.py#L281-L290)

## 诊断接口设计与参数校验

诊断接口（diagnosis.py）围绕诊断会话的全生命周期进行设计，核心功能包括会话管理、流式对话和执行反馈。接口通过Pydantic模型进行严格的参数校验，确保输入数据的完整性和有效性。

`DiagnosisSessionCreate`模型定义了创建会话时的请求参数，其中`problem_description`字段强制要求长度在10到2000个字符之间，确保问题描述的充分性。流式对话接口`stream_diagnosis_chat`接收`StreamChatRequest`模型，该模型同样对`message`字段进行最小长度校验。

```mermaid
classDiagram
class DiagnosisSessionCreate {
+str problem_description
+Dict[str, Any] initial_context
}
class StreamChatRequest {
+str message
+MessageType message_type
+Dict[str, Any] context
}
class ExecutionFeedbackRequest {
+str step_id
+str execution_type
+Dict[str, Any] execution_result
}
class SessionListResponse {
+List[DiagnosisSessionResponse] sessions
+int total
+int page
+int size
}
DiagnosisSessionCreate --> StreamChatRequest : "用于创建会话"
StreamChatRequest --> ExecutionFeedbackRequest : "用于执行反馈"
SessionListResponse <-- DiagnosisSessionCreate : "包含多个"
```

**图源**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [diagnosis.py](file://backend/app/models/schemas/diagnosis.py#L11-L14)

**本节源码**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L291-L301)
- [diagnosis.py](file://backend/app/models/schemas/diagnosis.py#L11-L14)

## 命令执行接口设计模式

命令执行接口（execution.py）采用异步执行与同步执行相结合的设计模式，以满足不同场景下的性能和响应需求。`execute_command`端点通过`async_execution`参数决定执行模式：当为`True`时，命令被提交到消息队列进行异步处理，立即返回任务ID；当为`False`时，系统同步执行命令并返回完整结果。

该接口使用`ExecutionRequest`模型封装请求参数，包括`command`（要执行的命令）、`environment`（执行环境变量）、`timeout`（超时时间）等。批量执行接口`execute_batch`允许一次性提交多个命令，通过`sequential`参数控制执行顺序，并可选择在遇到错误时停止执行。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant ExecutionAPI as "执行API"
participant ExecutionEngine as "执行引擎"
participant TaskQueue as "任务队列"
Client->>ExecutionAPI : POST /api/v1/execution/execute
ExecutionAPI->>ExecutionAPI : 校验ExecutionRequest
alt 同步执行
ExecutionAPI->>ExecutionEngine : execute_command()
ExecutionEngine-->>ExecutionAPI : 返回ExecutionResult
ExecutionAPI-->>Client : 返回执行结果
else 异步执行
ExecutionAPI->>TaskQueue : send_execution_task()
TaskQueue-->>ExecutionAPI : 返回任务ID
ExecutionAPI-->>Client : 返回任务提交成功
end
```

**图源**
- [execution.py](file://backend/app/api/v1/execution.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)

**本节源码**
- [execution.py](file://backend/app/api/v1/execution.py#L312-L320)

## 知识检索API分页与过滤

知识检索API（knowledge.py）提供了全面的文档管理和智能搜索功能。分页设计采用标准的`page`和`size`参数，响应体中包含`total`字段，便于前端实现分页控件。`get_documents`端点支持通过`category`参数进行类别过滤。

搜索功能`search_documents`是其核心，它接收`SearchRequest`模型，该模型包含`query`（搜索关键词）、`top_k`（返回结果数量）、`threshold`（相似度阈值）和`filters`（过滤条件）等参数。过滤条件允许用户根据元数据（如用户ID、类别）进一步缩小搜索范围，实现精准检索。

```mermaid
flowchart TD
Start([开始搜索]) --> ValidateInput["验证SearchRequest参数"]
ValidateInput --> InputValid{"输入有效?"}
InputValid --> |否| ReturnError["返回400错误"]
InputValid --> |是| ApplyFilters["应用用户过滤条件"]
ApplyFilters --> PerformSearch["调用向量服务搜索"]
PerformSearch --> GetResults["获取搜索结果"]
GetResults --> FormatResponse["格式化为SearchResult列表"]
FormatResponse --> ReturnSuccess["返回200及结果"]
ReturnError --> End([结束])
ReturnSuccess --> End
```

**图源**
- [knowledge.py](file://backend/app/api/v1/knowledge.py#L302-L311)
- [vector_service.py](file://backend/app/services/vector/vector_service.py)

**本节源码**
- [knowledge.py](file://backend/app/api/v1/knowledge.py#L302-L311)

## 会话生命周期管理

会话管理API（session_management.py）提供了一套完整的会话生命周期管理功能。`SessionCreateRequest`模型定义了创建会话所需的丰富信息，包括用户、系统、组织和联系人信息，以及会话优先级和分类。

会话状态机定义了从创建到完成的完整状态流转，包括`ACTIVE`、`COMPLETED`、`SUSPENDED`、`FAILED`和`EXPIRED`等状态。`update_session`端点允许通过`SessionUpdateRequest`模型更新会话的多个属性。`get_session_statistics`端点提供了会话的统计概览，包括总数、各状态数量和平均解决时间。

```mermaid
stateDiagram-v2
[*] --> CREATED
CREATED --> ACTIVE : ACTIVATED
ACTIVE --> PROCESSING : PROCESSING_STARTED
PROCESSING --> WAITING_INPUT : USER_INPUT_REQUIRED
WAITING_INPUT --> PROCESSING : USER_INPUT_RECEIVED
PROCESSING --> COMPLETED : COMPLETED
PROCESSING --> FAILED : FAILED
ACTIVE --> PAUSED : PAUSED
PAUSED --> ACTIVE : RESUMED
CREATED --> CANCELLED : CANCELLED
ACTIVE --> CANCELLED : CANCELLED
PROCESSING --> CANCELLED : CANCELLED
PAUSED --> CANCELLED : CANCELLED
CREATED --> EXPIRED : EXPIRED
WAITING_INPUT --> EXPIRED : EXPIRED
PAUSED --> EXPIRED : EXPIRED
```

**图源**
- [session_management.py](file://backend/app/api/v1/session_management.py#L321-L329)
- [lifecycle_manager.py](file://backend/app/services/session/lifecycle_manager.py)

**本节源码**
- [session_management.py](file://backend/app/api/v1/session_management.py#L321-L329)

## Pydantic模型与数据验证

系统广泛使用Pydantic模型来定义API的请求和响应结构，实现了数据的序列化、反序列化和验证。`LoginRequest`模型在`auth.py`中定义，对`username`和`password`字段设置了最小和最大长度限制，确保了登录凭证的安全性。

在`diagnosis.py`中，`DiagnosisSessionCreate`模型通过`Field(..., min_length=10, max_length=2000)`确保了问题描述的充分性。所有响应模型（如`DiagnosisSessionResponse`）都继承自`BaseModel`，并利用`Config`类中的`from_attributes = True`配置，使其能够直接从SQLAlchemy ORM模型实例化，简化了数据转换。

```mermaid
classDiagram
class LoginRequest {
+str username
+str password
}
class RegisterRequest {
+str username
+str password
+EmailStr email
+str full_name
}
class UserResponse {
+str id
+str username
+str email
+str full_name
+str role
+bool is_active
}
class LoginResponse {
+str access_token
+str refresh_token
+str token_type
+int expires_in
+UserResponse user
}
LoginRequest <|-- RegisterRequest : "继承"
LoginResponse --> UserResponse : "包含"
```

**图源**
- [auth.py](file://backend/app/api/v1/auth.py)
- [auth.py](file://backend/app/models/schemas/auth.py#L7-L10)

**本节源码**
- [auth.py](file://backend/app/models/schemas/auth.py#L7-L10)
- [diagnosis.py](file://backend/app/models/schemas/diagnosis.py#L11-L14)

## HTTP状态码与响应规范

API严格遵循HTTP状态码语义，确保客户端能够准确理解响应结果。成功操作返回`200 OK`或`201 Created`，例如`create_diagnosis_session`成功时返回`201`。客户端错误（如参数校验失败）返回`400 Bad Request`，未授权访问返回`401 Unauthorized`，权限不足返回`403 Forbidden`，资源未找到返回`404 Not Found`。

所有响应体采用统一的JSON格式，包含`code`、`message`和`data`三个顶层字段。`data`字段包含具体的业务数据，`code`为业务状态码（如200表示成功），`message`为人类可读的消息。对于分页响应，`data`中包含`total`、`page`和`size`等分页信息。

```mermaid
erDiagram
RESPONSE ||--o{ DATA : "包含"
RESPONSE {
int code
string message
}
DATA {
json data
}
PAGINATION_DATA ||--o{ DATA : "扩展"
PAGINATION_DATA {
int total
int page
int size
}
SESSION_DATA ||--o{ DATA : "扩展"
SESSION_DATA {
string session_id
string problem_description
string status
}
```

**本节源码**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [execution.py](file://backend/app/api/v1/execution.py)
- [knowledge.py](file://backend/app/api/v1/knowledge.py)

## 中间件集成与安全控制

API通过中间件机制实现了安全与限流控制。`auth.py`中的`get_current_user`依赖项负责JWT令牌的验证，确保只有经过身份验证的用户才能访问受保护的端点。`require_auth`装饰器为需要认证的函数提供了便捷的保护。

`rate_limit.py`中的`RateLimitMiddleware`实现了基于Redis的API限流。它为不同路径配置了不同的限流策略，例如`/api/v1/auth/login`每分钟最多10次请求，`/api/v1/execution/execute`每分钟最多30次。中间件在响应头中添加`X-RateLimit-Limit`、`X-RateLimit-Remaining`和`X-RateLimit-Reset`，便于客户端实现重试逻辑。

```mermaid
sequenceDiagram
participant Client
participant Middleware
participant API
Client->>Middleware : 发送请求
Middleware->>Middleware : 获取客户端ID (用户ID或IP)
Middleware->>Middleware : 检查限流状态
alt 超过限制
Middleware-->>Client : 429 Too Many Requests
Note right of Middleware : 包含重试头信息
else 未超过限制
Middleware->>API : 转发请求
API-->>Middleware : 返回响应
Middleware->>Middleware : 添加限流响应头
Middleware-->>Client : 返回响应
end
```

**图源**
- [auth.py](file://backend/app/api/v1/auth.py)
- [rate_limit.py](file://backend/app/middleware/rate_limit.py)

**本节源码**
- [auth.py](file://backend/app/api/v1/auth.py)
- [rate_limit.py](file://backend/app/middleware/rate_limit.py)

## 典型调用示例

以下为诊断会话创建和知识搜索的典型调用示例。

**创建诊断会话**
```http
POST /api/v1/diagnosis/sessions HTTP/1.1
Content-Type: application/json
Authorization: Bearer <access_token>

{
  "problem_description": "网站无法访问",
  "initial_context": {
    "domain": "www.example.com"
  }
}
```

**知识库搜索**
```http
POST /api/v1/knowledge/search HTTP/1.1
Content-Type: application/json
Authorization: Bearer <access_token>

{
  "query": "如何解决网络连接超时",
  "top_k": 5,
  "threshold": 0.7,
  "filters": {
    "category": "network"
  }
}
```

**异常响应示例**
```json
{
  "code": 500,
  "message": "创建会话失败",
  "data": null
}
```

**本节源码**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [knowledge.py](file://backend/app/api/v1/knowledge.py)