# HTTP服务检查结果解析指导

## API接口信息
- **接口名称**: HTTP服务可用性检查
- **HTTP方法**: POST
- **API路径**: /connectivity/http-check
- **用途**: 检查Web服务的HTTP响应状态,验证服务可用性

## 成功状态识别规则

### 成功标识判断
当API返回包含`status_code`字段时,表示HTTP检查已执行完成(无论服务是否可用)。

成功执行的典型响应:
```json
{
  "status_code": 200,
  "availability_status": "available",
  "response_time": 145,
  "content_length": 15420,
  "ssl_info": {
    "enabled": true,
    "valid": true
  }
}
```

### 关键信息提取

检查完成后,必须保留以下信息:

1. **status_code** (HTTP状态码)
   - 用途: 判断服务可用性的核心依据
   - 数据类型: 整数
   - 常见值: 200, 301, 302, 403, 404, 500, 502, 503

2. **availability_status** (可用性状态)
   - 可能值: "available"(可用), "degraded"(降级), "unavailable"(不可用)
   - 数据类型: 字符串

3. **response_time** (响应时间)
   - 用途: 服务性能评估
   - 数据类型: 整数(毫秒)

4. **ssl_info** (SSL/TLS信息)
   - 用途: 安全性评估
   - 包含字段: enabled(是否启用), valid(证书是否有效)

## 服务可用性评估规则

### HTTP状态码分类

根据`status_code`判断服务状态:

1. **完全可用** (2xx系列)
   - 200 OK: 请求成功,服务正常
   - 描述: "Web服务运行正常"

2. **重定向** (3xx系列)
   - 301 Moved Permanently: 永久重定向
   - 302 Found: 临时重定向
   - 描述: "服务已重定向,但功能正常"

3. **客户端错误** (4xx系列)
   - 400 Bad Request: 请求格式错误
   - 401 Unauthorized: 需要身份验证
   - 403 Forbidden: 禁止访问
   - 404 Not Found: 资源不存在
   - 描述: "客户端请求问题或权限限制"

4. **服务器错误** (5xx系列)
   - 500 Internal Server Error: 服务器内部错误
   - 502 Bad Gateway: 网关错误
   - 503 Service Unavailable: 服务不可用
   - 504 Gateway Timeout: 网关超时
   - 描述: "服务器端故障"

### 性能评估规则

根据`response_time`评估服务性能:

- **优秀**: response_time < 200ms
  - 描述: "响应速度优秀"

- **良好**: 200ms ≤ response_time < 500ms
  - 描述: "响应速度良好"

- **一般**: 500ms ≤ response_time < 1000ms
  - 描述: "响应速度一般"

- **较慢**: 1000ms ≤ response_time < 3000ms
  - 描述: "响应较慢,可能影响用户体验"

- **很慢**: response_time ≥ 3000ms
  - 描述: "响应非常慢,存在性能问题"

## 下一步决策指导

### 服务正常时的决策路径

当status_code为2xx时:
1. **状态**: 服务运行正常
2. **结论**: 网站可以正常访问
3. **操作**: 诊断完成,生成总结报告

### 服务异常时的决策路径

根据不同的错误类型,选择不同的处理路径:

1. **4xx客户端错误**
   - 跳转至: "访问权限检查"步骤
   - 目的: 检查认证配置和访问控制策略

2. **5xx服务器错误**
   - 跳转至: "服务进程状态检查"步骤
   - 目的: 检查Web服务器进程、资源使用情况

3. **连接失败/超时**
   - 跳转至: "端口监听状态检查"步骤
   - 目的: 确认HTTP服务端口是否正常监听

## 用户友好的结果描述

### 服务正常时的描述模板

```
✅ HTTP服务检查通过

URL: {url}
状态码: {status_code} ({状态码描述})
可用性: 服务正常可用
响应时间: {response_time}ms ({性能评级})
SSL/TLS: {SSL状态描述}

✅ 诊断结论: 网站可以正常访问,所有检查项均通过。
```

### 服务异常时的描述模板

```
❌ HTTP服务异常

URL: {url}
状态码: {status_code} ({状态码描述})
可用性: {availability_status}
响应时间: {response_time}ms

问题分析:
{根据状态码给出的具体分析}

建议操作:
{根据错误类型提供的具体建议}
```

## 参数映射转换规则

| 当前步骤字段 | 映射到下一步 | 目标参数名 | 用途说明 |
|-------------|-------------|-----------|---------|
| url | 权限检查 | service_url | 服务地址 |
| status_code | 错误分析 | http_status | HTTP状态码 |
| response_time | 性能分析 | baseline_response_time | 响应时间基线 |

## AI分析提示词模板

```
第一步: 读取status_code字段,识别HTTP状态码类别(2xx/3xx/4xx/5xx)
第二步: 根据状态码判断服务可用性
第三步: 读取response_time字段,评估服务性能
第四步: 检查ssl_info字段,评估安全性
第五步: 根据状态码决定下一步操作
第六步: 生成用户友好的检查结果描述

状态码2xx:
  - 服务正常,诊断完成
  - 生成成功总结报告

状态码4xx:
  - 跳转到访问权限检查
  - 提供权限配置建议

状态码5xx:
  - 跳转到服务进程检查
  - 提供服务器故障排查建议

连接失败:
  - 跳转到端口监听检查
  - 提供网络配置建议
```

## 常见场景处理示例

### 场景1: 服务完全正常

**API响应**:
```json
{
  "status_code": 200,
  "availability_status": "available",
  "response_time": 128,
  "content_length": 25680,
  "ssl_info": {
    "enabled": true,
    "valid": true,
    "expires_days": 89
  }
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "service_status": "fully_available",
  "performance_grade": "A",
  "security_grade": "A",
  "next_step": {
    "action": "diagnosis_complete",
    "conclusion": "服务运行正常"
  },
  "user_message": "✅ HTTP服务检查通过。状态码200(请求成功),响应时间128ms(优秀),SSL证书有效(89天后过期)。网站可以正常访问。"
}
```

### 场景2: 404资源不存在

**API响应**:
```json
{
  "status_code": 404,
  "availability_status": "degraded",
  "response_time": 45,
  "content_length": 1250
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "service_status": "client_error",
  "error_type": "not_found",
  "next_step": {
    "action": "check_resource_path",
    "description": "验证URL路径是否正确"
  },
  "user_message": "❌ HTTP请求返回404错误(资源不存在)。可能原因: 1)URL路径错误 2)资源已删除或移动。请检查访问地址是否正确。"
}
```

### 场景3: 503服务不可用

**API响应**:
```json
{
  "status_code": 503,
  "availability_status": "unavailable",
  "response_time": 89,
  "content_length": 0
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "service_status": "server_error",
  "error_type": "service_unavailable",
  "next_step": {
    "action": "check_service_process",
    "description": "检查Web服务器进程状态"
  },
  "user_message": "❌ 服务器返回503错误(服务不可用)。可能原因: 1)服务器过载 2)服务维护中 3)服务进程异常。将检查服务器进程状态。"
}
```

### 场景4: SSL证书无效

**API响应**:
```json
{
  "status_code": 200,
  "availability_status": "available",
  "response_time": 210,
  "ssl_info": {
    "enabled": true,
    "valid": false,
    "error": "Certificate expired"
  }
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "service_status": "available_with_warning",
  "security_grade": "C",
  "warning": "SSL证书已过期",
  "next_step": {
    "action": "diagnosis_complete_with_warning",
    "warning_message": "服务可用但存在安全隐患"
  },
  "user_message": "⚠️ HTTP服务可用但SSL证书已过期。服务响应正常(200),但HTTPS连接不安全。建议: 尽快更新SSL证书以确保通信安全。"
}
```

## 注意事项

1. 某些服务可能配置了IP白名单,导致403错误
2. 重定向(3xx)需要检查Location头确定目标地址
3. SSL证书验证失败可能是证书过期或域名不匹配
4. 响应时间包括DNS解析、TCP握手、SSL握手和HTTP响应
5. 空的content_length可能表示HEAD请求或错误响应
