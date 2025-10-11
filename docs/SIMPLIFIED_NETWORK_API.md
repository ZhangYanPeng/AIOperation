# 简化版网管API规范文档

## 概述

本文档定义了与知识库驱动诊断系统完全对齐的简化版网管API接口规范。

**设计原则**:
1. 最小化输入参数 - 每个接口只需1个核心参数
2. 扁平化响应结构 - 移除嵌套,直接返回数据
3. 与知识库完全对齐 - 返回字段与知识库文档期望字段完全一致

**服务地址**: `http://localhost:9000`

---

## DNS域名解析

### 接口信息

- **路径**: `POST /dns/resolve`
- **描述**: 解析域名获取IP地址
- **超时**: 5秒

### 请求参数

```json
{
    "domain": "www.example.com"
}
```

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| domain | string | ✅ | 要解析的域名 |

### 响应格式

**成功响应**:
```json
{
    "status": "success",
    "domain": "www.example.com",
    "resolved_ips": ["93.184.216.34", "93.184.216.35"],
    "primary_ip": "93.184.216.34",
    "response_time": 45,
    "error": null
}
```

**失败响应**:
```json
{
    "status": "failed",
    "domain": "nonexistent.example.com",
    "resolved_ips": [],
    "primary_ip": null,
    "response_time": null,
    "error": "DNS resolution failed: domain not found"
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 解析状态: `success` / `failed` |
| domain | string | 请求的域名 |
| resolved_ips | array | 解析得到的所有IP地址列表 |
| primary_ip | string\|null | 主要IP地址(列表中的第一个), null表示解析失败 |
| response_time | number\|null | 响应时间(毫秒), null表示解析失败 |
| error | string\|null | 错误信息, null表示无错误 |

### 测试示例

```bash
# 成功示例
curl -X POST http://localhost:9000/dns/resolve \
  -H "Content-Type: application/json" \
  -d '{"domain":"www.google.com"}'

# 失败示例
curl -X POST http://localhost:9000/dns/resolve \
  -H "Content-Type: application/json" \
  -d '{"domain":"fail.example.com"}'
```

---

## Ping连通性测试

### 接口信息

- **路径**: `POST /ping/test`
- **描述**: 测试与目标IP/主机的网络连通性
- **超时**: 10秒

### 请求参数

```json
{
    "target": "8.8.8.8"
}
```

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| target | string | ✅ | 目标IP地址或主机名 |

### 响应格式

**完全可达**:
```json
{
    "status": "success",
    "target": "8.8.8.8",
    "connectivity": "fully_reachable",
    "packet_loss_rate": 0.02,
    "avg_rtt": 35.5,
    "error": null
}
```

**部分可达**:
```json
{
    "status": "success",
    "target": "192.168.1.200",
    "connectivity": "partially_reachable",
    "packet_loss_rate": 0.65,
    "avg_rtt": 285.3,
    "error": null
}
```

**不可达**:
```json
{
    "status": "success",
    "target": "192.168.1.100",
    "connectivity": "unreachable",
    "packet_loss_rate": 1.0,
    "avg_rtt": null,
    "error": null
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 测试状态: `success` / `failed` |
| target | string | 测试目标 |
| connectivity | string | 连通性评估: `fully_reachable` / `partially_reachable` / `unreachable` |
| packet_loss_rate | number | 丢包率(0.0-1.0), 1.0表示完全不通 |
| avg_rtt | number\|null | 平均往返时间(毫秒), null表示不可达 |
| error | string\|null | 错误信息, null表示无错误 |

### 连通性评估标准

| 状态 | 条件 | 说明 |
|------|------|------|
| fully_reachable | 丢包率 < 10% | 网络连通性良好 |
| partially_reachable | 丢包率 10%-70% | 网络连通性较差,存在丢包 |
| unreachable | 丢包率 > 70% | 网络不可达或严重丢包 |

### 测试示例

```bash
# 可达示例
curl -X POST http://localhost:9000/ping/test \
  -H "Content-Type: application/json" \
  -d '{"target":"8.8.8.8"}'

# 不可达示例
curl -X POST http://localhost:9000/ping/test \
  -H "Content-Type: application/json" \
  -d '{"target":"192.168.1.100"}'
```

---

## HTTP服务可用性检查

### 接口信息

- **路径**: `POST /http/check`
- **描述**: 检查HTTP/HTTPS服务的可用性
- **超时**: 10秒

### 请求参数

```json
{
    "url": "http://www.example.com"
}
```

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| url | string | ✅ | 要检查的完整URL |

### 响应格式

**可用**:
```json
{
    "status": "success",
    "url": "http://www.example.com",
    "http_status_code": 200,
    "availability": "available",
    "response_time": 450,
    "error": null
}
```

**降级(慢)**:
```json
{
    "status": "success",
    "url": "http://slow.example.com",
    "http_status_code": 200,
    "availability": "degraded",
    "response_time": 8500,
    "error": null
}
```

**不可达(连接失败)**:
```json
{
    "status": "success",
    "url": "http://fail.example.com",
    "http_status_code": 0,
    "availability": "unreachable",
    "response_time": null,
    "error": "Connection timeout"
}
```

**不可达(404)**:
```json
{
    "status": "success",
    "url": "http://www.example.com/notfound",
    "http_status_code": 404,
    "availability": "unreachable",
    "response_time": 250,
    "error": "Page not found"
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 检查状态: `success` / `failed` |
| url | string | 检查的URL |
| http_status_code | number | HTTP响应状态码, 0表示连接失败 |
| availability | string | 可用性评估: `available` / `degraded` / `unreachable` |
| response_time | number\|null | 响应时间(毫秒), null表示连接失败 |
| error | string\|null | 错误信息, null表示无错误 |

### HTTP状态码说明

| 状态码范围 | 含义 | 对应availability |
|----------|------|-----------------|
| 200-299 | 请求成功 | available / degraded(取决于响应时间) |
| 300-399 | 重定向 | available |
| 400-499 | 客户端错误 | unreachable |
| 500-599 | 服务器错误 | unreachable |
| 0 | 连接失败 | unreachable |

### 可用性评估标准

| 状态 | 条件 | 说明 |
|------|------|------|
| available | 状态码 2xx/3xx 且 响应时间 < 3秒 | 服务正常可用 |
| degraded | 状态码 2xx/3xx 但 响应时间 ≥ 3秒 | 服务可用但性能降级 |
| unreachable | 状态码 0/4xx/5xx | 服务不可达或出错 |

### 测试示例

```bash
# 可用示例
curl -X POST http://localhost:9000/http/check \
  -H "Content-Type: application/json" \
  -d '{"url":"http://www.example.com"}'

# 慢速示例
curl -X POST http://localhost:9000/http/check \
  -H "Content-Type: application/json" \
  -d '{"url":"http://slow.example.com"}'

# 不可达示例
curl -X POST http://localhost:9000/http/check \
  -H "Content-Type: application/json" \
  -d '{"url":"http://fail.example.com"}'
```

---

## 向后兼容

为保持向后兼容性,旧路径仍然可用:

| 新路径 | 旧路径(兼容) |
|--------|-------------|
| POST /dns/resolve | POST /api/v1/dns/resolve |
| POST /ping/test | POST /api/v1/connectivity/ping |
| POST /http/check | POST /api/v1/connectivity/http-check |

**建议**: 新开发使用简化路径

---

## 与知识库对齐验证

### DNS解析接口

**知识库文档**: `knowledge_base/parsing/api_parsing_dns.md`

**期望字段**: ✅
- status
- resolved_ips
- primary_ip
- response_time

**实际返回**: ✅ 完全匹配(额外包含domain和error字段)

### Ping测试接口

**知识库文档**: `knowledge_base/parsing/api_parsing_ping.md`

**期望字段**: ✅
- connectivity
- packet_loss_rate
- avg_rtt

**实际返回**: ✅ 完全匹配(额外包含status、target和error字段)

### HTTP检查接口

**知识库文档**: `knowledge_base/parsing/api_parsing_http.md`

**期望字段**: ✅
- http_status_code
- availability
- response_time

**实际返回**: ✅ 完全匹配(额外包含status、url和error字段)

---

## 错误处理

所有接口统一的错误响应格式:

```json
{
    "status": "failed",
    ...  // 其他字段(可能为null)
    "error": "具体错误信息"
}
```

**注意**: 即使发生错误,HTTP状态码仍为200,通过`status`字段判断实际结果。

---

## 部署和启动

### 使用Python启动

```bash
cd mock_services
python3 simplified_network_api.py
```

### 使用Docker启动(可选)

```bash
docker build -t simplified-network-api -f Dockerfile.network .
docker run -p 9000:9000 simplified-network-api
```

### 验证服务

```bash
# 健康检查
curl http://localhost:9000/health

# 查看API信息
curl http://localhost:9000

# API文档
浏览器访问: http://localhost:9000/docs
```

---

## 版本历史

**v1.0.0** (2024)
- 初始版本
- 实现DNS、Ping、HTTP三个核心接口
- 与知识库文档完全对齐
- 简化参数和响应结构
