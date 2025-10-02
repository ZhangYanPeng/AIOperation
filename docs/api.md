# 运维智能诊断系统 API 文档

## 概述

运维智能诊断系统提供RESTful API接口，支持智能对话式故障诊断、执行引擎、知识库管理等功能。

- **API版本**: v1
- **基础URL**: `http://localhost:8000/api/v1`
- **认证方式**: JWT Bearer Token
- **响应格式**: JSON

## 通用响应格式

所有API接口都遵循统一的响应格式：

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "timestamp": 1638360000.123,
  "request_id": "uuid-string"
}
```

| 字段 | 类型 | 描述 |
|------|------|------|
| code | Integer | 状态码 |
| message | String | 响应消息 |
| data | Object/Array | 业务数据 |
| timestamp | Float | 响应时间戳 |
| request_id | String | 请求追踪ID |

## 错误码定义

| 错误码 | 描述 | 场景 |
|--------|------|------|
| 200 | 成功 | 请求正常处理 |
| 400 | 请求参数错误 | 参数校验失败 |
| 401 | 未授权 | Token无效或过期 |
| 403 | 权限不足 | 无访问权限 |
| 404 | 资源不存在 | 会话或文档不存在 |
| 429 | 请求过于频繁 | 触发限流 |
| 500 | 系统内部错误 | 服务器异常 |
| 503 | 服务不可用 | 大模型服务异常 |

## 认证接口

### 用户登录

**接口地址**: `POST /auth/login`

**请求参数**:
```json
{
  "username": "admin",
  "password": "admin123"
}
```

**响应示例**:
```json
{
  "code": 200,
  "message": "登录成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "id": "uuid-string",
      "username": "admin",
      "email": "admin@example.com",
      "full_name": "Administrator",
      "role": "admin",
      "is_active": true
    }
  }
}
```

### 刷新Token

**接口地址**: `POST /auth/refresh`

**请求参数**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### 用户注册

**接口地址**: `POST /auth/register`

**请求参数**:
```json
{
  "username": "newuser",
  "password": "password123",
  "email": "user@example.com",
  "full_name": "New User"
}
```

### 获取当前用户信息

**接口地址**: `GET /auth/me`

**请求头**:
```
Authorization: Bearer <access_token>
```

## 诊断接口

### 获取诊断会话列表

**接口地址**: `GET /diagnosis/sessions`

**查询参数**:
- `page`: 页码（默认1）
- `size`: 每页大小（默认20）
- `status`: 会话状态筛选

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "sessions": [
      {
        "id": "uuid-string",
        "problem_description": "服务器CPU使用率过高",
        "status": "active",
        "created_at": "2024-01-20T10:00:00Z",
        "updated_at": "2024-01-20T10:30:00Z"
      }
    ],
    "total": 10,
    "page": 1,
    "size": 20
  }
}
```

### 创建诊断会话

**接口地址**: `POST /diagnosis/sessions`

**请求参数**:
```json
{
  "problem_description": "Web服务响应缓慢，需要排查问题",
  "initial_context": {
    "server_info": "Ubuntu 20.04, 8GB RAM",
    "service_type": "web_application",
    "priority": "high"
  }
}
```

### 获取会话详情

**接口地址**: `GET /diagnosis/sessions/{session_id}`

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "session": {
      "id": "uuid-string",
      "problem_description": "Web服务响应缓慢",
      "status": "active",
      "messages": [
        {
          "id": "uuid-string",
          "message_type": "user",
          "content": "服务器响应很慢，请帮忙诊断",
          "created_at": "2024-01-20T10:00:00Z"
        }
      ],
      "execution_steps": []
    }
  }
}
```

### 流式对话诊断

**接口地址**: `POST /diagnosis/sessions/{session_id}/stream`

**请求参数**:
```json
{
  "message": "请检查系统负载情况",
  "message_type": "user"
}
```

**响应类型**: Server-Sent Events (SSE)

**事件类型**:
- `thinking`: AI思考状态
- `token`: 流式Token推送
- `action_plan`: 执行计划生成
- `complete`: 响应完成

**事件示例**:
```
data: {"type": "thinking", "status": "analyzing", "message": "正在分析问题..."}

data: {"type": "token", "token": "根据", "token_index": 1}

data: {"type": "action_plan", "analysis": "系统负载过高", "next_steps": [...]}

data: {"type": "complete", "session_id": "uuid-string"}
```

### 提交执行反馈

**接口地址**: `POST /diagnosis/sessions/{session_id}/feedback`

**请求参数**:
```json
{
  "step_id": "uuid-string",
  "execution_type": "manual",
  "execution_result": {
    "command": "top -n 1",
    "output": "top命令输出结果...",
    "exit_code": 0,
    "duration_ms": 1500
  }
}
```

## 执行引擎接口

### 手动执行命令

**接口地址**: `POST /execution/manual`

**请求参数**:
```json
{
  "session_id": "uuid-string",
  "step_id": "uuid-string",
  "command": "ps aux | grep nginx",
  "target_host": "localhost",
  "timeout_seconds": 30
}
```

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "execution_id": "uuid-string",
    "status": "pending",
    "estimated_duration": 30
  }
}
```

### 获取执行结果

**接口地址**: `GET /execution/{execution_id}/result`

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "execution_id": "uuid-string",
    "status": "success",
    "command": "ps aux | grep nginx",
    "output": "nginx进程列表...",
    "error_output": "",
    "exit_code": 0,
    "duration_ms": 1200,
    "started_at": "2024-01-20T10:00:00Z",
    "completed_at": "2024-01-20T10:00:01Z"
  }
}
```

## 知识库接口

### 上传文档

**接口地址**: `POST /knowledge/documents`

**请求类型**: `multipart/form-data`

**请求参数**:
- `file`: 文档文件
- `document_type`: 文档类型 (text/pdf/word/markdown)
- `category`: 文档分类
- `tags`: 标签列表（JSON数组）

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "document_id": "uuid-string",
    "status": "processing",
    "estimated_completion_time": "2024-01-20T10:05:00Z"
  }
}
```

### 获取文档列表

**接口地址**: `GET /knowledge/documents`

**查询参数**:
- `category`: 分类筛选
- `tags`: 标签筛选
- `page`: 页码
- `size`: 每页大小
- `query`: 搜索关键词

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "documents": [
      {
        "id": "uuid-string",
        "title": "Nginx配置指南",
        "document_type": "markdown",
        "category": "web_server",
        "tags": ["nginx", "configuration"],
        "status": "ready",
        "created_at": "2024-01-20T10:00:00Z"
      }
    ],
    "total": 5,
    "page": 1,
    "size": 20
  }
}
```

### 搜索知识库

**接口地址**: `GET /knowledge/search`

**查询参数**:
- `query`: 搜索关键词
- `limit`: 返回结果数量限制
- `category`: 分类限制

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "results": [
      {
        "document_id": "uuid-string",
        "title": "Nginx性能优化",
        "content_snippet": "对于高并发场景，可以调整worker_processes...",
        "relevance_score": 0.95,
        "category": "web_server"
      }
    ],
    "total": 3,
    "query": "nginx优化"
  }
}
```

## 管理员接口

### 获取所有用户

**接口地址**: `GET /admin/users`

**权限要求**: 管理员

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "users": [
      {
        "id": "uuid-string",
        "username": "user1",
        "email": "user1@example.com",
        "role": "user",
        "is_active": true,
        "created_at": "2024-01-20T10:00:00Z"
      }
    ],
    "total": 10
  }
}
```

### 获取系统状态

**接口地址**: `GET /admin/system/status`

**权限要求**: 管理员

**响应示例**:
```json
{
  "code": 200,
  "data": {
    "system_info": {
      "cpu_usage": 45.2,
      "memory_usage": 68.5,
      "disk_usage": 32.1
    },
    "service_status": {
      "database": "healthy",
      "redis": "healthy",
      "kafka": "healthy",
      "ollama": "healthy"
    },
    "active_sessions": 15,
    "total_users": 100
  }
}
```

## WebSocket接口

### 实时会话通信

**连接地址**: `ws://localhost:8000/api/v1/ws/diagnosis/{session_id}`

**连接认证**: 通过query参数传递token
```
ws://localhost:8000/api/v1/ws/diagnosis/{session_id}?token=<access_token>
```

**消息类型**:

#### 客户端发送
```json
{
  "type": "user_message",
  "content": "请检查磁盘使用情况",
  "session_id": "uuid-string"
}
```

#### 服务端推送
```json
{
  "type": "thinking",
  "status": "analyzing",
  "message": "正在分析磁盘使用情况...",
  "progress": 30
}

{
  "type": "token_stream",
  "token": "系统",
  "token_index": 1,
  "is_complete": false
}

{
  "type": "execution_progress",
  "step_id": "uuid-string",
  "status": "running",
  "progress": 50
}

{
  "type": "session_update",
  "session_id": "uuid-string",
  "status": "active",
  "metadata": {}
}
```

## SDK示例

### Python SDK示例

```python
import requests
import json

class AIOperationClient:
    def __init__(self, base_url, token=None):
        self.base_url = base_url
        self.token = token
        self.session = requests.Session()
        if token:
            self.session.headers.update({
                'Authorization': f'Bearer {token}'
            })
    
    def login(self, username, password):
        response = self.session.post(
            f'{self.base_url}/auth/login',
            json={'username': username, 'password': password}
        )
        data = response.json()
        if data['code'] == 200:
            self.token = data['data']['access_token']
            self.session.headers.update({
                'Authorization': f'Bearer {self.token}'
            })
        return data
    
    def create_session(self, problem_description):
        response = self.session.post(
            f'{self.base_url}/diagnosis/sessions',
            json={'problem_description': problem_description}
        )
        return response.json()
    
    def upload_document(self, file_path, category='general'):
        with open(file_path, 'rb') as f:
            files = {'file': f}
            data = {'category': category}
            response = self.session.post(
                f'{self.base_url}/knowledge/documents',
                files=files,
                data=data
            )
        return response.json()

# 使用示例
client = AIOperationClient('http://localhost:8000/api/v1')
client.login('admin', 'admin123')
result = client.create_session('服务器CPU使用率过高')
print(result)
```

### JavaScript SDK示例

```javascript
class AIOperationClient {
    constructor(baseUrl, token = null) {
        this.baseUrl = baseUrl;
        this.token = token;
    }
    
    async login(username, password) {
        const response = await fetch(`${this.baseUrl}/auth/login`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await response.json();
        if (data.code === 200) {
            this.token = data.data.access_token;
        }
        return data;
    }
    
    async createSession(problemDescription) {
        const response = await fetch(`${this.baseUrl}/diagnosis/sessions`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.token}`
            },
            body: JSON.stringify({problem_description: problemDescription})
        });
        return await response.json();
    }
    
    connectWebSocket(sessionId) {
        const ws = new WebSocket(
            `ws://localhost:8000/api/v1/ws/diagnosis/${sessionId}?token=${this.token}`
        );
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('收到消息:', data);
        };
        
        return ws;
    }
}

// 使用示例
const client = new AIOperationClient('http://localhost:8000/api/v1');
await client.login('admin', 'admin123');
const session = await client.createSession('服务器响应缓慢');
const ws = client.connectWebSocket(session.data.session_id);
```

## 限流说明

API接口实施以下限流策略：

- **用户级限流**: 每个用户每分钟最多100个请求
- **IP级限流**: 每个IP每分钟最多200个请求
- **接口级限流**: 某些资源密集型接口有单独限制

超出限流时返回429状态码：
```json
{
  "code": 429,
  "message": "请求过于频繁，请稍后再试",
  "data": {
    "retry_after": 60
  }
}
```

## 更新日志

### v1.0.0 (2024-01-20)
- 初始版本发布
- 基础认证和用户管理
- 诊断会话功能
- 知识库管理
- 执行引擎基础功能

## 技术支持

- API文档: http://localhost:8000/docs
- GitHub: https://github.com/aioperation/ai-operation
- 技术支持: dev@aioperation.com