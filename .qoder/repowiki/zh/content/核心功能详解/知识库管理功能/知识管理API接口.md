# 知识管理API接口

<cite>
**本文档引用的文件**   
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py)
- [document_category_management.py](file://backend/app/api/v1/document_category_management.py)
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py)
- [rate_limit.py](file://backend/app/middleware/rate_limit.py)
- [auth.py](file://backend/app/middleware/auth.py)
- [knowledge_management.py](file://backend/app/services/knowledge/knowledge_management.py)
</cite>

## 目录
1. [简介](#简介)
2. [API认证机制](#api认证机制)
3. [知识条目管理](#知识条目管理)
4. [知识分类管理](#知识分类管理)
5. [知识搜索与查询](#知识搜索与查询)
6. [流式上传与分块传输](#流式上传与分块传输)
7. [分页与过滤语法](#分页与过滤语法)
8. [速率限制策略](#速率限制策略)
9. [错误码说明](#错误码说明)
10. [客户端调用示例](#客户端调用示例)

## 简介
知识管理API提供了一套完整的知识库管理功能，支持知识条目的创建、批量导入、条件查询、更新、删除和分类管理。API采用RESTful设计风格，使用JSON作为数据交换格式，并通过JWT进行身份认证。系统支持复杂的知识分类体系，涵盖故障诊断、接口文档、最佳实践和案例研究等主要分类。

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L1-L50)

## API认证机制
所有API端点都需要通过JWT（JSON Web Token）进行身份认证。客户端需要在HTTP请求头中包含Authorization字段，格式为"Bearer <token>"。认证中间件会验证token的有效性，并从token中提取用户ID用于权限控制。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Auth as "认证中间件"
participant API as "API端点"
Client->>Auth : 请求(含Authorization头)
Auth->>Auth : 验证JWT token
alt token有效
Auth->>API : 添加用户ID到请求上下文
API->>Client : 返回请求结果
else token无效
Auth->>Client : 返回401错误
end
```

**Diagram sources **
- [auth.py](file://backend/app/middleware/auth.py#L14-L38)

## 知识条目管理
知识条目管理API支持知识条目的CRUD操作，包括创建、读取、更新和删除。

### 创建知识条目
使用POST方法创建新的知识条目。

**HTTP方法**: POST  
**URL路径**: `/api/v1/knowledge/items`  
**请求头**: `Authorization: Bearer <token>`  
**请求体(JSON schema)**:
```json
{
  "title": "知识标题",
  "content": "知识内容",
  "content_type": "markdown|json|text|html",
  "category_id": "分类ID",
  "tags": ["标签1", "标签2"],
  "keywords": "关键词",
  "priority": 5,
  "source": "来源",
  "author": "作者"
}
```

**响应格式**:
```json
{
  "status": "success",
  "message": "知识项创建成功",
  "knowledge_id": "know_20240101_120000"
}
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L188)

### 获取知识条目
通过知识条目ID获取特定知识条目。

**HTTP方法**: GET  
**URL路径**: `/api/v1/knowledge/items/{knowledge_id}`  
**请求头**: `Authorization: Bearer <token>`  
**响应格式**:
```json
{
  "id": "know_001",
  "title": "交换机端口故障诊断方法",
  "content": "# 交换机端口故障诊断...",
  "content_type": "markdown",
  "category_id": "cat_diagnosis",
  "category_name": "故障诊断",
  "tags": ["交换机", "端口", "故障诊断"],
  "keywords": "交换机 端口 故障 诊断 链路",
  "priority": 8,
  "confidence_score": 0.9,
  "quality_score": 0.85,
  "usage_count": 15,
  "positive_feedback_count": 12,
  "negative_feedback_count": 2,
  "average_rating": 4.2,
  "source": "manual",
  "author": "admin",
  "reviewer": "expert",
  "review_status": "approved",
  "is_active": true,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00",
  "last_used_at": "2024-01-01T12:00:00"
}
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L290-L326)

## 知识分类管理
知识分类管理API提供了对知识分类的完整管理功能。

### 创建知识分类
创建新的知识分类。

**HTTP方法**: POST  
**URL路径**: `/api/v1/knowledge/categories`  
**请求头**: `Authorization: Bearer <token>`  
**请求体(JSON schema)**:
```json
{
  "category_name": "分类名称",
  "parent_id": "父分类ID",
  "description": "描述",
  "color": "#2196F3",
  "icon": "图标",
  "sort_order": 0
}
```

**响应格式**:
```json
{
  "status": "success",
  "message": "知识分类创建成功",
  "category_id": "cat_20240101_120000"
}
```

### 获取分类列表
获取所有知识分类的列表。

**HTTP方法**: GET  
**URL路径**: `/api/v1/knowledge/categories`  
**请求头**: `Authorization: Bearer <token>`  
**响应格式**:
```json
[
  {
    "id": "cat_diagnosis",
    "category_name": "故障诊断",
    "parent_id": null,
    "description": "网络故障诊断相关知识",
    "color": "#2196F3",
    "icon": "folder",
    "sort_order": 0,
    "is_active": true,
    "children_count": 0,
    "knowledge_count": 1,
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
]
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L289)

## 知识搜索与查询
知识搜索API支持基于关键词、分类、标签等条件的复合查询。

### 搜索知识条目
执行知识搜索。

**HTTP方法**: POST  
**URL路径**: `/api/v1/knowledge/search`  
**请求头**: `Authorization: Bearer <token>`  
**请求体(JSON schema)**:
```json
{
  "query": "搜索关键词",
  "category_id": "分类ID",
  "tags": ["标签1", "标签2"],
  "content_type": "markdown|json|text|html",
  "min_quality_score": 0.5,
  "limit": 20
}
```

**响应格式**:
```json
{
  "items": [
    {
      "id": "know_001",
      "title": "交换机端口故障诊断方法",
      "content": "# 交换机端口故障诊断...",
      "content_type": "markdown",
      "category_id": "cat_diagnosis",
      "category_name": "故障诊断",
      "tags": ["交换机", "端口", "故障诊断"],
      "keywords": "交换机 端口 故障 诊断 链路",
      "priority": 8,
      "confidence_score": 0.9,
      "quality_score": 0.85,
      "usage_count": 15,
      "positive_feedback_count": 12,
      "negative_feedback_count": 2,
      "average_rating": 4.2,
      "source": "manual",
      "author": "admin",
      "reviewer": "expert",
      "review_status": "approved",
      "is_active": true,
      "created_at": "2024-01-01T12:00:00",
      "updated_at": "2024-01-01T12:00:00",
      "last_used_at": "2024-01-01T12:00:00"
    }
  ],
  "total_count": 1,
  "search_time_ms": 50,
  "suggestions": ["交换机", "路由器", "VLAN"]
}
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L326)

## 流式上传与分块传输
流式上传API支持大文件的分块传输和错误恢复。

### 流式对话API
实现流式响应的对话功能。

**HTTP方法**: POST  
**URL路径**: `/api/v1/diagnosis/sessions/{session_id}/stream-chat`  
**请求头**: `Authorization: Bearer <token>`  
**请求体(JSON schema)**:
```json
{
  "session_id": "会话ID",
  "message": "用户消息",
  "message_type": "user",
  "context": {}
}
```

**响应格式**: `text/event-stream`  
**分块传输机制**:
- 使用SSE（Server-Sent Events）协议
- 每个数据块以`data: `开头，以`\n\n`结尾
- 支持的事件类型包括：start、step、analysis、diagnosis_step、conclusion、diagnosis_path、end、error
- 客户端可以实时接收和处理每个数据块

**错误恢复策略**:
1. 服务端维护会话状态，支持断点续传
2. 客户端记录已接收的数据块，网络中断后可请求重传
3. 使用Redis存储会话上下文，确保服务重启后状态不丢失
4. 实现心跳机制，检测连接状态

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Server as "服务器"
Client->>Server : POST /stream-chat
Server->>Client : data : {"type" : "start", ...}\n\n
Server->>Client : data : {"type" : "step", ...}\n\n
Server->>Client : data : {"type" : "analysis", ...}\n\n
Server->>Client : data : {"type" : "diagnosis_step", ...}\n\n
Server->>Client : data : {"type" : "conclusion", ...}\n\n
Server->>Client : data : {"type" : "diagnosis_path", ...}\n\n
Server->>Client : data : {"type" : "end", ...}\n\n
```

**Diagram sources **
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L100-L240)

**Section sources**
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L100-L240)

## 分页与过滤语法
API支持标准的分页参数和灵活的搜索过滤语法。

### 分页参数
大多数列表接口支持以下分页参数：

| 参数 | 类型 | 必需 | 描述 | 示例 |
|------|------|------|------|------|
| page | int | 否 | 页码，从1开始 | page=1 |
| page_size | int | 否 | 每页大小，范围1-100 | page_size=20 |
| limit | int | 否 | 限制返回数量 | limit=50 |
| offset | int | 否 | 偏移量 | offset=0 |

### 搜索过滤语法
支持复杂的搜索过滤条件：

**过滤条件**:
- `category_id`: 按分类ID过滤
- `tags`: 按标签数组过滤（AND逻辑）
- `content_type`: 按内容类型过滤
- `min_quality_score`: 按最低质量分数过滤
- `priority`: 按优先级范围过滤

**搜索语法**:
- 支持全文搜索，匹配标题、内容和关键词
- 支持模糊匹配和同义词扩展
- 支持搜索建议功能

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L326)
- [document_category_management.py](file://backend/app/api/v1/document_category_management.py#L300-L512)

## 速率限制策略
API实施了基于Redis的速率限制策略，防止滥用和保护系统资源。

### 限流配置
不同API路径有不同的限流规则：

| API路径 | 请求限制 | 时间窗口(秒) | 描述 |
|--------|---------|------------|------|
| /api/v1/auth/login | 10 | 60 | 登录接口限流 |
| /api/v1/auth/register | 5 | 60 | 注册接口限流 |
| /api/v1/diagnosis/stream | 10 | 60 | AI调用限流 |
| /api/v1/execution/execute | 30 | 60 | 执行接口限流 |
| /api/v1/knowledge/search | 50 | 60 | 搜索接口限流 |
| /api/v1/knowledge/documents | 10 | 60 | 文件上传限流 |

### 限流响应头
成功请求会返回以下限流相关信息：

| 响应头 | 描述 |
|--------|------|
| X-RateLimit-Limit | 限制的请求数 |
| X-RateLimit-Remaining | 剩余请求数 |
| X-RateLimit-Reset | 重置时间戳 |

### 限流算法
使用滑动窗口算法（sliding window）实现精确的速率控制：

```mermaid
flowchart TD
Start([开始]) --> GetClientID["获取客户端标识"]
GetClientID --> GetRateLimit["获取路径限流配置"]
GetRateLimit --> CheckRateLimit["检查限流状态"]
CheckRateLimit --> IsAllowed{"允许请求?"}
IsAllowed --> |是| ProcessRequest["处理请求"]
IsAllowed --> |否| Return429["返回429错误"]
ProcessRequest --> AddRateLimitHeaders["添加限流响应头"]
AddRateLimitHeaders --> ReturnResponse["返回响应"]
Return429 --> ReturnResponse
ReturnResponse --> End([结束])
```

**Diagram sources **
- [rate_limit.py](file://backend/app/middleware/rate_limit.py#L17-L195)

**Section sources**
- [rate_limit.py](file://backend/app/middleware/rate_limit.py#L17-L195)

## 错误码说明
API返回标准的HTTP状态码和详细的错误信息。

### 常见错误码
| 错误码 | 错误类型 | 含义 | 解决建议 |
|-------|--------|------|---------|
| 400 | Bad Request | 请求参数错误 | 检查请求体JSON格式和必填字段 |
| 401 | Unauthorized | 未授权访问 | 检查Authorization头和JWT token有效性 |
| 403 | Forbidden | 权限不足 | 确认用户角色是否有访问该资源的权限 |
| 404 | Not Found | 资源不存在 | 检查URL路径和资源ID是否正确 |
| 422 | Unprocessable Entity | 请求无法处理 | 检查请求体数据是否符合schema定义 |
| 429 | Too Many Requests | 请求过于频繁 | 等待一段时间后重试，参考Retry-After头 |
| 500 | Internal Server Error | 服务器内部错误 | 联系管理员，提供错误详情 |

### 错误响应格式
```json
{
  "detail": "错误描述信息",
  "headers": {
    "WWW-Authenticate": "Bearer"
  }
}
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L326)
- [auth.py](file://backend/app/middleware/auth.py#L70-L89)

## 客户端调用示例
提供curl命令和Python客户端调用代码片段。

### curl命令示例
```bash
# 创建知识条目
curl -X POST "http://localhost:8000/api/v1/knowledge/items" \
  -H "Authorization: Bearer your-jwt-token" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "新知识条目",
    "content": "知识内容",
    "category_id": "cat_diagnosis"
  }'

# 搜索知识
curl -X POST "http://localhost:8000/api/v1/knowledge/search" \
  -H "Authorization: Bearer your-jwt-token" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "交换机故障"
  }'

# 流式对话
curl -X POST "http://localhost:8000/api/v1/diagnosis/sessions/session-123/stream-chat" \
  -H "Authorization: Bearer your-jwt-token" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "网站无法访问"
  }'
```

### Python客户端调用
```python
import requests
import json

class KnowledgeApiClient:
    def __init__(self, base_url, token):
        self.base_url = base_url
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    def create_knowledge_item(self, title, content, category_id=None):
        """创建知识条目"""
        url = f"{self.base_url}/api/v1/knowledge/items"
        data = {
            "title": title,
            "content": content
        }
        if category_id:
            data["category_id"] = category_id
            
        response = requests.post(url, headers=self.headers, json=data)
        return response.json()
    
    def search_knowledge(self, query, category_id=None):
        """搜索知识"""
        url = f"{self.base_url}/api/v1/knowledge/search"
        data = {"query": query}
        if category_id:
            data["category_id"] = category_id
            
        response = requests.post(url, headers=self.headers, json=data)
        return response.json()
    
    def stream_diagnosis(self, session_id, message):
        """流式诊断"""
        url = f"{self.base_url}/api/v1/diagnosis/sessions/{session_id}/stream-chat"
        data = {"message": message}
        
        response = requests.post(
            url, 
            headers=self.headers, 
            json=data, 
            stream=True
        )
        
        for line in response.iter_lines():
            if line:
                # 处理SSE数据块
                decoded_line = line.decode('utf-8')
                if decoded_line.startswith('data:'):
                    data = json.loads(decoded_line[5:])
                    print(f"事件类型: {data['type']}")
                    print(f"数据: {data['data']}")

# 使用示例
client = KnowledgeApiClient("http://localhost:8000", "your-jwt-token")

# 创建知识条目
result = client.create_knowledge_item(
    "交换机配置指南", 
    "配置交换机VLAN的步骤...",
    "cat_diagnosis"
)
print(result)

# 搜索知识
search_result = client.search_knowledge("VLAN配置")
print(search_result)

# 流式诊断
client.stream_diagnosis("session-123", "网站无法访问")
```

**Section sources**
- [knowledge_management.py](file://backend/app/api/v1/knowledge_management.py#L137-L326)
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py#L100-L240)