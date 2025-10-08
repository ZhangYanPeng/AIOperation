# 智能运维系统 API 接口文档

## 1. 接口概述

智能运维系统提供完整的RESTful API接口，支持智能体管理、知识库操作、会话管理、执行引擎等核心功能。所有接口遵循统一的设计规范和安全标准。

### 1.1 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **协议**: HTTP/HTTPS
- **数据格式**: JSON
- **字符编码**: UTF-8
- **认证方式**: JWT Token

### 1.2 通用响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "timestamp": "2024-01-01T12:00:00Z",
  "request_id": "req_123456789"
}
```

### 1.3 错误响应格式

```json
{
  "code": 400,
  "message": "请求参数错误",
  "error": "ValidationError",
  "details": {
    "field": "user_id",
    "reason": "必填字段"
  },
  "timestamp": "2024-01-01T12:00:00Z",
  "request_id": "req_123456789"
}
```

## 2. 认证授权接口

### 2.1 用户登录

**接口描述**: 用户身份验证并获取访问令牌

**请求信息**:
- **Method**: POST
- **URL**: `/auth/login`
- **Content-Type**: application/json

**请求参数**:
```json
{
  "username": "admin",
  "password": "password123"
}
```

**响应示例**:
```json
{
  "code": 200,
  "message": "登录成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user_info": {
      "user_id": "user_001",
      "username": "admin",
      "role": "admin",
      "permissions": ["read", "write", "admin"]
    }
  }
}
```

### 2.2 令牌刷新

**接口描述**: 刷新访问令牌

**请求信息**:
- **Method**: POST
- **URL**: `/auth/refresh`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "令牌刷新成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 3600
  }
}
```

## 3. 智能体管理接口

### 3.1 获取智能体列表

**接口描述**: 获取系统中所有智能体的信息

**请求信息**:
- **Method**: GET
- **URL**: `/agents`
- **Headers**: `Authorization: Bearer <token>`

**查询参数**:
- `agent_type`: 智能体类型过滤 (可选)
- `status`: 状态过滤 (可选)
- `page`: 页码，默认1
- `size`: 页大小，默认20

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "agents": [
      {
        "agent_id": "diag_001",
        "agent_type": "diagnosis",
        "name": "诊断智能体",
        "status": "active",
        "capabilities": ["network_diagnosis", "problem_analysis"],
        "current_load": 25,
        "total_operations": 1250,
        "success_rate": 95.2,
        "avg_response_time": 2.3,
        "created_at": "2024-01-01T10:00:00Z",
        "updated_at": "2024-01-01T12:00:00Z"
      }
    ],
    "total": 10,
    "page": 1,
    "size": 20
  }
}
```

### 3.2 创建智能体

**接口描述**: 创建新的智能体实例

**请求信息**:
- **Method**: POST
- **URL**: `/agents`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "agent_type": "diagnosis",
  "name": "网络诊断智能体",
  "capabilities": ["network_diagnosis", "ping_test", "traceroute"],
  "configuration": {
    "max_concurrent_tasks": 10,
    "timeout_seconds": 30,
    "retry_attempts": 3
  }
}
```

**响应示例**:
```json
{
  "code": 201,
  "message": "智能体创建成功",
  "data": {
    "agent_id": "diag_002",
    "status": "created"
  }
}
```

### 3.3 获取智能体详情

**接口描述**: 获取特定智能体的详细信息

**请求信息**:
- **Method**: GET
- **URL**: `/agents/{agent_id}`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "agent_id": "diag_001",
    "agent_type": "diagnosis",
    "name": "诊断智能体",
    "status": "active",
    "capabilities": ["network_diagnosis", "problem_analysis"],
    "configuration": {
      "max_concurrent_tasks": 10,
      "timeout_seconds": 30
    },
    "statistics": {
      "total_operations": 1250,
      "success_operations": 1190,
      "failed_operations": 60,
      "success_rate": 95.2,
      "avg_response_time": 2.3,
      "last_operation_time": "2024-01-01T11:55:00Z"
    },
    "current_tasks": [
      {
        "task_id": "task_001",
        "operation": "network_diagnosis",
        "status": "running",
        "started_at": "2024-01-01T11:50:00Z"
      }
    ]
  }
}
```

### 3.4 更新智能体配置

**接口描述**: 更新智能体的配置信息

**请求信息**:
- **Method**: PUT
- **URL**: `/agents/{agent_id}`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "name": "更新后的智能体名称",
  "configuration": {
    "max_concurrent_tasks": 15,
    "timeout_seconds": 45
  }
}
```

### 3.5 删除智能体

**接口描述**: 删除指定的智能体

**请求信息**:
- **Method**: DELETE
- **URL**: `/agents/{agent_id}`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "智能体删除成功"
}
```

## 4. 知识库管理接口

### 4.1 搜索知识

**接口描述**: 在知识库中搜索相关知识条目

**请求信息**:
- **Method**: GET
- **URL**: `/knowledge/search`
- **Headers**: `Authorization: Bearer <token>`

**查询参数**:
- `query`: 搜索关键词 (必填)
- `category`: 知识分类过滤 (可选)
- `limit`: 返回结果数量限制，默认10
- `threshold`: 相似度阈值，默认0.7

**响应示例**:
```json
{
  "code": 200,
  "message": "搜索完成",
  "data": {
    "query": "网络连接故障",
    "results": [
      {
        "id": "kb_001",
        "title": "LAN网络连接故障排查指南",
        "category": "troubleshooting",
        "content": "网络连接故障的常见原因包括...",
        "relevance_score": 0.95,
        "tags": ["网络", "故障", "诊断"],
        "created_by": "admin",
        "created_at": "2024-01-01T09:00:00Z",
        "updated_at": "2024-01-01T10:30:00Z"
      }
    ],
    "total": 5,
    "search_time": 0.15
  }
}
```

### 4.2 添加知识条目

**接口描述**: 向知识库添加新的知识条目

**请求信息**:
- **Method**: POST
- **URL**: `/knowledge`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "title": "交换机端口故障处理流程",
  "category": "troubleshooting",
  "content": "当发现交换机端口故障时，应按以下步骤处理：1. 检查物理连接...",
  "tags": ["交换机", "端口", "故障处理"],
  "source": "运维手册",
  "priority": "high"
}
```

**响应示例**:
```json
{
  "code": 201,
  "message": "知识条目创建成功",
  "data": {
    "knowledge_id": "kb_100",
    "status": "created"
  }
}
```

### 4.3 获取知识详情

**接口描述**: 获取特定知识条目的详细信息

**请求信息**:
- **Method**: GET
- **URL**: `/knowledge/{knowledge_id}`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": "kb_001",
    "title": "LAN网络连接故障排查指南",
    "category": "troubleshooting",
    "content": "详细的故障排查步骤...",
    "tags": ["网络", "故障", "诊断"],
    "metadata": {
      "difficulty": "medium",
      "estimated_time": "30分钟",
      "required_tools": ["ping", "traceroute"]
    },
    "statistics": {
      "view_count": 150,
      "useful_count": 142,
      "rating": 4.8,
      "last_used": "2024-01-01T11:30:00Z"
    },
    "created_by": "admin",
    "created_at": "2024-01-01T09:00:00Z",
    "updated_at": "2024-01-01T10:30:00Z"
  }
}
```

### 4.4 更新知识条目

**接口描述**: 更新现有的知识条目

**请求信息**:
- **Method**: PUT
- **URL**: `/knowledge/{knowledge_id}`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "title": "更新后的标题",
  "content": "更新后的内容",
  "tags": ["更新", "标签"]
}
```

### 4.5 删除知识条目

**接口描述**: 删除指定的知识条目

**请求信息**:
- **Method**: DELETE
- **URL**: `/knowledge/{knowledge_id}`
- **Headers**: `Authorization: Bearer <token>`

### 4.6 知识反馈

**接口描述**: 对知识条目进行评价反馈

**请求信息**:
- **Method**: POST
- **URL**: `/knowledge/{knowledge_id}/feedback`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "rating": 5,
  "is_useful": true,
  "feedback_text": "这个知识条目很有帮助",
  "tags": ["有用", "清晰"]
}
```

## 5. 会话管理接口

### 5.1 创建会话

**接口描述**: 创建新的诊断会话

**请求信息**:
- **Method**: POST
- **URL**: `/sessions`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "problem_description": "办公网络无法访问外网",
  "urgency_level": "high",
  "system_info": {
    "network_segment": "192.168.1.0/24",
    "affected_devices": ["192.168.1.100", "192.168.1.101"],
    "symptoms": ["ping外网失败", "DNS解析异常"]
  },
  "organization_info": {
    "department": "IT部门",
    "contact": "张三",
    "phone": "13800138000"
  }
}
```

**响应示例**:
```json
{
  "code": 201,
  "message": "会话创建成功",
  "data": {
    "session_id": "sess_001",
    "status": "created",
    "created_at": "2024-01-01T12:00:00Z"
  }
}
```

### 5.2 获取会话列表

**接口描述**: 获取用户的会话列表

**请求信息**:
- **Method**: GET
- **URL**: `/sessions`
- **Headers**: `Authorization: Bearer <token>`

**查询参数**:
- `status`: 会话状态过滤 (可选)
- `start_date`: 开始日期 (可选)
- `end_date`: 结束日期 (可选)
- `page`: 页码，默认1
- `size`: 页大小，默认20

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "sessions": [
      {
        "session_id": "sess_001",
        "problem_description": "办公网络无法访问外网",
        "status": "completed",
        "urgency_level": "high",
        "created_at": "2024-01-01T12:00:00Z",
        "updated_at": "2024-01-01T12:30:00Z",
        "completion_time": "30分钟",
        "diagnosis_result": "网关配置问题",
        "resolution_status": "已解决"
      }
    ],
    "total": 25,
    "page": 1,
    "size": 20
  }
}
```

### 5.3 获取会话详情

**接口描述**: 获取特定会话的详细信息

**请求信息**:
- **Method**: GET
- **URL**: `/sessions/{session_id}`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "session_id": "sess_001",
    "problem_description": "办公网络无法访问外网",
    "status": "completed",
    "urgency_level": "high",
    "system_info": {
      "network_segment": "192.168.1.0/24",
      "affected_devices": ["192.168.1.100", "192.168.1.101"]
    },
    "diagnosis_timeline": [
      {
        "timestamp": "2024-01-01T12:00:00Z",
        "event": "会话创建",
        "agent": "system"
      },
      {
        "timestamp": "2024-01-01T12:05:00Z",
        "event": "开始诊断",
        "agent": "diag_001"
      },
      {
        "timestamp": "2024-01-01T12:10:00Z",
        "event": "执行ping测试",
        "agent": "exec_001",
        "details": "ping 8.8.8.8 - 失败"
      }
    ],
    "context_data": {
      "knowledge_used": ["kb_001", "kb_025"],
      "commands_executed": ["ping", "traceroute", "nslookup"],
      "apis_called": ["/api/network/status", "/api/gateway/config"]
    },
    "final_result": {
      "diagnosis": "网关DNS配置错误",
      "solution": "更新DNS服务器配置",
      "confidence": 0.92
    }
  }
}
```

### 5.4 更新会话状态

**接口描述**: 更新会话的状态或添加上下文信息

**请求信息**:
- **Method**: PUT
- **URL**: `/sessions/{session_id}`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "status": "in_progress",
  "context_update": {
    "new_symptoms": ["设备重启后问题依然存在"],
    "additional_info": "已检查物理连接正常"
  }
}
```

### 5.5 关闭会话

**接口描述**: 关闭指定的会话

**请求信息**:
- **Method**: POST
- **URL**: `/sessions/{session_id}/close`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "resolution_status": "resolved",
  "solution_summary": "更新了网关DNS配置，问题已解决",
  "user_satisfaction": 5
}
```

## 6. 执行引擎接口

### 6.1 执行HTTP请求

**接口描述**: 通过执行引擎调用外部HTTP接口

**请求信息**:
- **Method**: POST
- **URL**: `/execution/http`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "endpoint": "http://192.168.1.1/api/status",
  "method": "GET",
  "headers": {
    "Content-Type": "application/json"
  },
  "parameters": {
    "device_id": "router_001"
  },
  "timeout": 30,
  "retry_count": 3
}
```

**响应示例**:
```json
{
  "code": 200,
  "message": "请求执行成功",
  "data": {
    "execution_id": "exec_001",
    "request_info": {
      "url": "http://192.168.1.1/api/status?device_id=router_001",
      "method": "GET",
      "sent_at": "2024-01-01T12:15:00Z"
    },
    "response_info": {
      "status_code": 200,
      "headers": {
        "Content-Type": "application/json"
      },
      "body": {
        "device_status": "online",
        "uptime": "720小时",
        "cpu_usage": "15%"
      },
      "response_time": 1.2,
      "received_at": "2024-01-01T12:15:01Z"
    }
  }
}
```

### 6.2 执行诊断命令

**接口描述**: 执行网络诊断命令

**请求信息**:
- **Method**: POST
- **URL**: `/execution/command`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "command": "ping",
  "parameters": {
    "target": "8.8.8.8",
    "count": 4,
    "timeout": 5
  },
  "execution_context": {
    "session_id": "sess_001",
    "agent_id": "exec_001"
  }
}
```

**响应示例**:
```json
{
  "code": 200,
  "message": "命令执行完成",
  "data": {
    "execution_id": "cmd_001",
    "command": "ping -c 4 -W 5 8.8.8.8",
    "exit_code": 0,
    "stdout": "PING 8.8.8.8: 4 packets transmitted, 4 received, 0% packet loss",
    "stderr": "",
    "execution_time": 3.2,
    "started_at": "2024-01-01T12:20:00Z",
    "completed_at": "2024-01-01T12:20:03Z"
  }
}
```

### 6.3 获取执行历史

**接口描述**: 获取执行引擎的操作历史

**请求信息**:
- **Method**: GET
- **URL**: `/execution/history`
- **Headers**: `Authorization: Bearer <token>`

**查询参数**:
- `session_id`: 会话ID过滤 (可选)
- `execution_type`: 执行类型 (http/command) (可选)
- `start_date`: 开始日期 (可选)
- `end_date`: 结束日期 (可选)
- `page`: 页码，默认1
- `size`: 页大小，默认20

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "executions": [
      {
        "execution_id": "exec_001",
        "execution_type": "http",
        "target": "http://192.168.1.1/api/status",
        "status": "success",
        "response_time": 1.2,
        "session_id": "sess_001",
        "agent_id": "exec_001",
        "executed_at": "2024-01-01T12:15:00Z"
      }
    ],
    "total": 100,
    "page": 1,
    "size": 20
  }
}
```

## 7. 报告生成接口

### 7.1 生成诊断报告

**接口描述**: 为指定会话生成诊断报告

**请求信息**:
- **Method**: POST
- **URL**: `/reports/generate`
- **Headers**: `Authorization: Bearer <token>`

**请求参数**:
```json
{
  "session_id": "sess_001",
  "report_type": "detailed",
  "include_sections": [
    "problem_summary",
    "diagnosis_process",
    "solution_recommendations",
    "execution_logs"
  ]
}
```

**响应示例**:
```json
{
  "code": 200,
  "message": "报告生成成功",
  "data": {
    "report_id": "report_001",
    "session_id": "sess_001",
    "report_type": "detailed",
    "generated_at": "2024-01-01T12:45:00Z",
    "download_url": "/api/v1/reports/report_001/download",
    "content": {
      "problem_summary": {
        "description": "办公网络无法访问外网",
        "affected_systems": ["OA系统", "邮件服务"],
        "impact_level": "高"
      },
      "diagnosis_process": {
        "steps_performed": [
          "网络连通性测试",
          "DNS解析验证",
          "网关配置检查"
        ],
        "findings": [
          "内网通信正常",
          "外网ping失败",
          "DNS配置错误"
        ]
      },
      "solution_recommendations": [
        {
          "action": "更新DNS服务器配置",
          "priority": "高",
          "estimated_time": "10分钟"
        }
      ]
    }
  }
}
```

### 7.2 获取报告列表

**接口描述**: 获取报告列表

**请求信息**:
- **Method**: GET
- **URL**: `/reports`
- **Headers**: `Authorization: Bearer <token>`

### 7.3 下载报告

**接口描述**: 下载指定的报告文件

**请求信息**:
- **Method**: GET
- **URL**: `/reports/{report_id}/download`
- **Headers**: `Authorization: Bearer <token>`

## 8. 统计分析接口

### 8.1 获取系统统计

**接口描述**: 获取系统整体统计数据

**请求信息**:
- **Method**: GET
- **URL**: `/statistics/system`
- **Headers**: `Authorization: Bearer <token>`

**响应示例**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "period": "last_30_days",
    "sessions": {
      "total": 150,
      "completed": 142,
      "in_progress": 5,
      "failed": 3,
      "success_rate": 94.7
    },
    "agents": {
      "active_count": 8,
      "total_operations": 1500,
      "avg_response_time": 2.1
    },
    "knowledge_base": {
      "total_items": 250,
      "searches_performed": 800,
      "avg_relevance_score": 0.85
    },
    "execution_engine": {
      "http_requests": 400,
      "commands_executed": 600,
      "success_rate": 96.2
    }
  }
}
```

### 8.2 获取性能指标

**接口描述**: 获取系统性能指标

**请求信息**:
- **Method**: GET
- **URL**: `/statistics/performance`
- **Headers**: `Authorization: Bearer <token>`

### 8.3 获取用户满意度

**接口描述**: 获取用户满意度统计

**请求信息**:
- **Method**: GET
- **URL**: `/statistics/satisfaction`
- **Headers**: `Authorization: Bearer <token>`

## 9. 错误码说明

| 错误码 | 说明 | 描述 |
|--------|------|------|
| 200 | 成功 | 请求处理成功 |
| 201 | 创建成功 | 资源创建成功 |
| 400 | 请求错误 | 请求参数有误 |
| 401 | 未授权 | 需要身份验证 |
| 403 | 禁止访问 | 权限不足 |
| 404 | 资源不存在 | 请求的资源未找到 |
| 409 | 资源冲突 | 资源已存在或状态冲突 |
| 422 | 参数验证失败 | 请求参数格式错误 |
| 429 | 请求过于频繁 | 超出访问频率限制 |
| 500 | 服务器内部错误 | 服务器处理异常 |
| 502 | 网关错误 | 上游服务异常 |
| 503 | 服务不可用 | 服务临时不可用 |

## 10. SDK 和示例

### 10.1 Python SDK 示例

```python
from ai_operation_sdk import AIOperationClient

# 初始化客户端
client = AIOperationClient(
    base_url="http://localhost:8000/api/v1",
    access_token="your_access_token"
)

# 创建会话
session = client.sessions.create({
    "problem_description": "网络连接异常",
    "urgency_level": "medium"
})

# 搜索知识
results = client.knowledge.search("网络故障", limit=5)

# 执行诊断
execution = client.execution.run_command("ping", {"target": "8.8.8.8"})
```

### 10.2 JavaScript SDK 示例

```javascript
import { AIOperationClient } from 'ai-operation-sdk';

const client = new AIOperationClient({
  baseURL: 'http://localhost:8000/api/v1',
  accessToken: 'your_access_token'
});

// 创建会话
const session = await client.sessions.create({
  problemDescription: '网络连接异常',
  urgencyLevel: 'medium'
});

// 搜索知识
const results = await client.knowledge.search('网络故障', { limit: 5 });
```

## 11. 版本信息

- **当前版本**: v1.0.0
- **API版本**: v1
- **最后更新**: 2024-01-01
- **兼容性**: 向后兼容

## 12. 联系支持

- **技术支持**: support@ai-operation.com
- **文档反馈**: docs@ai-operation.com
- **开发者社区**: https://github.com/ai-operation/community