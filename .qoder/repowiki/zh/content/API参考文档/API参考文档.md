# API参考文档

<cite>
**本文档引用的文件**
- [auth.py](file://backend/app/api/v1/auth.py)
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py)
- [execution.py](file://backend/app/api/v1/execution.py)
- [knowledge.py](file://backend/app/api/v1/knowledge.py)
- [session_management.py](file://backend/app/api/v1/session_management.py)
- [websocket/manager.py](file://backend/app/api/websocket/manager.py)
- [websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py)
- [schemas/auth.py](file://backend/app/models/schemas/auth.py)
- [schemas/diagnosis.py](file://backend/app/models/schemas/diagnosis.py)
- [middleware/auth.py](file://backend/app/middleware/auth.py)
- [middleware/rate_limit.py](file://backend/app/middleware/rate_limit.py)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)
- [api.ts](file://frontend/src/services/api.ts)
- [diagnosis.ts](file://frontend/src/services/diagnosis.ts)
</cite>

## 目录
1. [简介](#简介)
2. [认证接口](#认证接口)
3. [诊断接口](#诊断接口)
4. [执行接口](#执行接口)
5. [知识库接口](#知识库接口)
6. [会话接口](#会话接口)
7. [WebSocket接口](#websocket接口)
8. [认证与安全](#认证与安全)
9. [速率限制与版本控制](#速率限制与版本控制)
10. [API调用示例](#api调用示例)
11. [典型交互场景](#典型交互场景)

## 简介
本API参考文档详细描述了运维智能诊断系统提供的所有公开RESTful API与WebSocket接口。系统采用模块化设计，按功能划分为认证、诊断、执行、知识库和会话管理等核心模块。所有REST API均遵循标准HTTP语义，使用JSON格式进行数据交换，并通过JWT实现安全认证。特别地，流式诊断接口采用SSE（Server-Sent Events）协议，支持实时诊断结果推送。WebSocket接口用于实时状态更新和事件通知。

**本文档引用的文件**
- [backend/app/main.py](file://backend/app/main.py#L1-L50)
- [README.md](file://README.md#L1-L100)

## 认证接口

提供用户身份验证和令牌管理功能。

### POST /api/v1/auth/login
用户登录并获取JWT访问令牌。

- **请求头**: `Content-Type: application/json`
- **请求体**: 引用 `AuthRequest` Pydantic模型（用户名和密码）
- **成功响应**: 返回包含`access_token`和`token_type`的JSON对象
- **状态码**:
  - `200 OK`: 登录成功
  - `401 Unauthorized`: 凭据无效
  - `422 Unprocessable Entity`: 输入数据验证失败

**本节来源**
- [auth.py](file://backend/app/api/v1/auth.py#L15-L50)
- [schemas/auth.py](file://backend/app/models/schemas/auth.py#L5-L20)

## 诊断接口

提供诊断会话创建、问题提交和结果获取功能。

### POST /api/v1/diagnosis/start
启动新的诊断会话。

- **请求头**: `Authorization: Bearer <token>`
- **请求体**: 包含诊断主题和初始问题的JSON
- **响应**: 返回会话ID和初始状态
- **状态码**: `201 Created`, `400 Bad Request`, `401 Unauthorized`

### POST /api/v1/diagnosis/{session_id}/question
向指定诊断会话提交问题。

- **路径参数**: `session_id` (会话唯一标识)
- **请求体**: 包含用户问题的JSON对象
- **响应**: 返回问题处理状态和预期响应方式

### GET /api/v1/diagnosis/{session_id}/report
获取指定诊断会话的最终报告。

- **响应**: 返回结构化的诊断报告，包含问题分析、根本原因和解决方案建议
- **状态码**: `200 OK`, `404 Not Found`

### SSE /api/v1/diagnosis/stream
流式诊断接口，通过SSE协议实时推送诊断进展。

- **实现机制**: 服务器保持长连接，分段推送诊断思考过程和中间结果
- **客户端处理**: 使用EventSource API监听`message`事件，实时更新UI
- **消息格式**: 每个SSE消息包含`data:`前缀，内容为JSON字符串
- **结束信号**: 服务器发送`[DONE]`标记表示流结束

```mermaid
sequenceDiagram
participant Client
participant API
participant Engine
Client->>API : GET /diagnosis/stream + 问题
API->>Engine : 启动诊断流处理
loop 流式响应
Engine->>API : 发送诊断片段
API->>Client : SSE message : {type, content}
end
Engine->>API : 发送[DONE]
API->>Client : 关闭连接
```

**图示来源**
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L20-L80)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py#L15-L60)

**本节来源**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L10-L120)
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L10-L100)
- [schemas/diagnosis.py](file://backend/app/models/schemas/diagnosis.py#L1-L30)

## 执行接口

提供自动化执行命令和操作的功能。

### POST /api/v1/execution/run
执行指定的运维命令。

- **请求体**: 包含命令类型、目标系统和参数的JSON
- **响应**: 返回执行任务ID和初始状态
- **异步处理**: 命令执行为异步操作，可通过任务ID查询状态

### GET /api/v1/execution/status/{task_id}
查询执行任务的当前状态。

- **路径参数**: `task_id`
- **响应**: 返回任务状态（pending, running, completed, failed）和结果摘要

**本节来源**
- [execution.py](file://backend/app/api/v1/execution.py#L15-L70)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py#L20-L50)

## 知识库接口

提供知识检索和管理功能。

### GET /api/v1/knowledge/search
在知识库中搜索相关信息。

- **查询参数**: `query` (搜索关键词), `category` (可选分类过滤)
- **响应**: 返回匹配的知识条目列表，包含相关度评分
- **支持**: 语义搜索和关键词搜索

### POST /api/v1/knowledge/upload
上传新的知识文档。

- **请求体**: Multipart表单，包含文件和元数据
- **处理**: 系统自动解析、分块并索引文档

**本节来源**
- [knowledge.py](file://backend/app/api/v1/knowledge.py#L10-L60)
- [knowledge_management.py](file://backend/app/services/knowledge/knowledge_management.py#L15-L40)

## 会话接口

提供会话生命周期管理功能。

### GET /api/v1/sessions
获取当前用户的所有会话列表。

- **响应**: 返回会话ID、创建时间、主题和状态的列表

### DELETE /api/v1/sessions/{session_id}
删除指定的会话及其相关数据。

- **清理**: 自动清理会话上下文、缓存和临时文件

**本节来源**
- [session_management.py](file://backend/app/api/v1/session_management.py#L12-L55)

## WebSocket接口

提供实时双向通信能力。

### 连接建立
- **连接URL**: `wss://<host>/ws/diagnosis/{session_id}`
- **认证**: 在查询参数中传递`token`参数
- **握手**: 服务器验证令牌后建立连接

### 消息格式
所有消息均为JSON格式：
```json
{
  "event": "事件类型",
  "data": { "负载数据" },
  "timestamp": "ISO时间戳"
}
```

### 事件类型
- `diagnosis_update`: 诊断进展更新
- `execution_status`: 执行任务状态变更
- `system_alert`: 系统告警通知
- `connection_status`: 连接状态信息

### 心跳机制
- **客户端**: 每30秒发送`ping`消息
- **服务器**: 收到`ping`后回复`pong`
- **超时**: 90秒未收到心跳则关闭连接

### 异常断开处理
- **客户端**: 实现指数退避重连策略
- **服务器**: 保留会话状态5分钟，支持连接恢复

```mermaid
sequenceDiagram
participant Client
participant Server
Client->>Server : WebSocket连接 + token
Server->>Client : 连接确认
loop 心跳维持
Client->>Server : ping
Server->>Client : pong
end
Client->>Server : 发送诊断更新
Server->>Client : 广播执行状态
```

**图示来源**
- [websocket/manager.py](file://backend/app/api/websocket/manager.py#L10-L50)
- [websocket/diagnosis.py](file://backend/app/api/websocket/diagnosis.py#L5-L30)

**本节来源**
- [websocket.py](file://api/websocket.py#L1-L100)
- [manager.py](file://backend/app/api/websocket/manager.py#L1-L80)

## 认证与安全

系统采用JWT（JSON Web Token）进行认证授权。

### JWT认证流程
1. 用户登录获取token
2. 后续请求在`Authorization`头中携带`Bearer <token>`
3. 服务器中间件验证token有效性
4. 验证通过后处理请求

### Token有效期
- **访问令牌**: 2小时
- **刷新令牌**: 7天
- **刷新机制**: 使用刷新令牌获取新的访问令牌

**本节来源**
- [middleware/auth.py](file://backend/app/middleware/auth.py#L15-L70)
- [auth.py](file://backend/app/api/v1/auth.py#L5-L100)

## 速率限制与版本控制

### 速率限制策略
- **基础限制**: 每分钟60次请求
- **流式接口**: 每分钟5次连接
- **突发容量**: 最多3次突发请求
- **实现**: 基于Redis的令牌桶算法

### 版本控制方案
- **URL路径版本**: `/api/v1/endpoint`
- **未来规划**: 支持`Accept`头版本控制
- **向后兼容**: 保证同一主版本内接口兼容性

**本节来源**
- [middleware/rate_limit.py](file://backend/app/middleware/rate_limit.py#L10-L40)
- [main.py](file://backend/app/main.py#L100-L120)

## API调用示例

### curl命令示例
```bash
# 获取令牌
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "secret"}'

# 流式诊断
curl -X GET "http://localhost:8000/api/v1/diagnosis/stream?question=网站无法访问" \
  -H "Authorization: Bearer <token>" \
  --no-buffer
```

### 前端调用代码片段
```typescript
// 使用axios调用流式接口
const response = await axios.get('/api/v1/diagnosis/stream', {
  params: { question: '网络延迟高' },
  headers: { Authorization: `Bearer ${token}` },
  responseType: 'stream'
});

// 使用EventSource处理SSE
const eventSource = new EventSource(
  `/api/v1/diagnosis/stream?question=${encodeURIComponent(question)}&token=${token}`
);
eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  updateUI(data);
};
```

**本节来源**
- [api.ts](file://frontend/src/services/api.ts#L1-L50)
- [diagnosis.ts](file://frontend/src/services/diagnosis.ts#L10-L80)

## 典型交互场景

### 启动诊断会话→发送问题→接收流式响应→获取最终报告

```mermaid
sequenceDiagram
participant User
participant Frontend
participant Backend
participant DiagnosisEngine
User->>Frontend : 输入诊断问题
Frontend->>Backend : POST /diagnosis/start
Backend->>Backend : 创建会话ID
Backend-->>Frontend : 返回会话ID
Frontend->>Backend : GET /diagnosis/stream + 问题
Backend->>DiagnosisEngine : 启动流式处理
loop 流式诊断
DiagnosisEngine->>Backend : 发送诊断片段
Backend->>Frontend : SSE消息
Frontend->>User : 实时更新诊断进展
end
DiagnosisEngine->>Backend : 发送[DONE]
Backend->>Backend : 生成最终报告
Backend-->>Frontend : 关闭SSE连接
Frontend->>Backend : GET /diagnosis/{id}/report
Backend-->>Frontend : 返回完整报告
Frontend->>User : 显示最终诊断结果
```

**图示来源**
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L1-L100)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py#L1-L80)
- [session_management.py](file://backend/app/api/v1/session_management.py#L1-L30)

**本节来源**
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L1-L100)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py#L1-L80)