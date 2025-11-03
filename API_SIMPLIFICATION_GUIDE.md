# 网管API接口简化指南

## 目标

精简网管API的参数和返回字段,只保留诊断所需的核心字段,与知识库文档完全对齐。

---

## 简化原则

1. **最小化输入参数**: 只保留必需参数,移除可选和高级参数
2. **标准化输出格式**: 统一返回结构,保留诊断关键字段
3. **与知识库对齐**: 确保返回字段与知识库文档中的期望字段一致

---

## DNS解析接口简化

### 当前接口 (复杂版)

**端点**: `POST /api/v1/dns/resolve`

**请求参数**:
```python
class DNSResolveRequest(BaseModel):
    domain: str = Field(..., description="要解析的域名")
    record_type: str = Field("A", description="DNS记录类型")  # ❌ 冗余
    dns_server: str = Field("auto", description="DNS服务器")  # ❌ 冗余
    timeout: int = Field(5, description="超时时间")  # ❌ 冗余
```

**返回数据**:
```json
{
    "code": 200,
    "message": "DNS resolution completed",
    "data": {
        "query_id": "dns_1234567890_001",  // ❌ 冗余
        "domain": "example.com",
        "record_type": "A",  // ❌ 冗余
        "status": "success",  // ✅ 核心字段
        "records": [...],  // ❌ 冗余(太详细)
        "resolved_ips": ["93.184.216.34"],  // ✅ 核心字段
        "primary_ip": "93.184.216.34",  // ✅ 核心字段
        "dns_server_used": "8.8.8.8",  // ⚠️ 可选
        "query_time": "2024-01-01T12:00:00",  // ⚠️ 可选
        "response_time_ms": 45  // ✅ 核心字段
    }
}
```

### 简化后接口 (推荐版)

**端点**: `POST /dns/resolve` (简化路径)

**请求参数**:
```python
class DNSResolveRequest(BaseModel):
    domain: str  # 只保留必需参数
```

**返回数据**:
```json
{
    "status": "success",  // 或 "failed"
    "domain": "example.com",
    "resolved_ips": ["93.184.216.34", "93.184.216.35"],
    "primary_ip": "93.184.216.34",
    "response_time": 45,  // 毫秒
    "error": null  // 失败时包含错误信息
}
```

**字段说明**:
- `status`: 解析状态 (success/failed)
- `domain`: 请求的域名
- `resolved_ips`: 解析得到的所有IP地址
- `primary_ip`: 主要IP地址(列表中的第一个)
- `response_time`: 响应时间(毫秒)
- `error`: 错误信息(失败时)

**与知识库对齐**: ✅
- 知识库文档期望字段: status, resolved_ips, primary_ip, response_time
- 简化后完全匹配

---

## Ping测试接口简化

### 当前接口 (复杂版)

**端点**: `POST /api/v1/connectivity/ping`

**请求参数**:
```python
class PingRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    count: int = Field(10, description="ping包数量")  // ❌ 冗余
    timeout: int = Field(5, description="超时时间")  // ❌ 冗余
```

**返回数据**:
```json
{
    "code": 200,
    "message": "Ping test completed",
    "data": {
        "target": "8.8.8.8",
        "packets_sent": 10,  // ❌ 冗余
        "packets_received": 9,  // ⚠️ 可选
        "packet_loss": "10.0%",  // ❌ 冗余(字符串格式)
        "packet_loss_rate": 0.1,  // ✅ 核心字段
        "avg_rtt": 35.5,  // ✅ 核心字段
        "connectivity_status": "fully_reachable",  // ✅ 核心字段
        "timestamp": "2024-01-01T12:00:00"  // ⚠️ 可选
    }
}
```

### 简化后接口 (推荐版)

**端点**: `POST /ping/test` (简化路径)

**请求参数**:
```python
class PingRequest(BaseModel):
    target: str  # 只保留必需参数
```

**返回数据**:
```json
{
    "status": "success",
    "target": "8.8.8.8",
    "connectivity": "fully_reachable",  // fully_reachable, partially_reachable, unreachable
    "packet_loss_rate": 0.1,  // 0.0-1.0
    "avg_rtt": 35.5,  // 毫秒, null表示不可达
    "error": null
}
```

**字段说明**:
- `status`: 测试状态 (success/failed)
- `target`: 测试目标
- `connectivity`: 连通性评估
  - `fully_reachable`: 完全可达(丢包率<10%)
  - `partially_reachable`: 部分可达(丢包率10%-70%)
  - `unreachable`: 不可达(丢包率>70%)
- `packet_loss_rate`: 丢包率 (0.0-1.0)
- `avg_rtt`: 平均往返时间(毫秒), null表示不可达
- `error`: 错误信息

**与知识库对齐**: ✅
- 知识库文档期望字段: connectivity, packet_loss_rate, avg_rtt
- 简化后完全匹配

---

## HTTP检查接口简化

### 当前接口 (复杂版)

**端点**: `POST /api/v1/connectivity/http-check`

**请求参数**:
```python
class HTTPCheckRequest(BaseModel):
    url: str = Field(..., description="要检查的URL")
    method: str = Field("GET", description="HTTP方法")  // ❌ 冗余
    timeout: int = Field(10, description="超时时间")  // ❌ 冗余
```

**返回数据**:
```json
{
    "code": 200,
    "message": "HTTP check completed",
    "data": {
        "url": "http://example.com",
        "status_code": 200,  // ✅ 核心字段
        "availability_status": "available",  // ✅ 核心字段
        "response_time_ms": 450,  // ✅ 核心字段
        "error": null,  // ✅ 核心字段
        "timestamp": "2024-01-01T12:00:00"  // ⚠️ 可选
    }
}
```

### 简化后接口 (推荐版)

**端点**: `POST /http/check` (简化路径)

**请求参数**:
```python
class HTTPCheckRequest(BaseModel):
    url: str  # 只保留必需参数
```

**返回数据**:
```json
{
    "status": "success",
    "url": "http://example.com",
    "http_status_code": 200,  // HTTP状态码, 0表示连接失败
    "availability": "available",  // available, degraded, unreachable
    "response_time": 450,  // 毫秒, null表示不可达
    "error": null
}
```

**字段说明**:
- `status`: 检查状态 (success/failed)
- `url`: 检查的URL
- `http_status_code`: HTTP响应状态码
  - 200-299: 正常
  - 300-399: 重定向
  - 400-499: 客户端错误
  - 500-599: 服务器错误
  - 0: 连接失败
- `availability`: 可用性评估
  - `available`: 可用(状态码200-299,响应时间<3s)
  - `degraded`: 降级(状态码200-299,响应时间>3s)
  - `unreachable`: 不可达(连接失败或状态码4xx/5xx)
- `response_time`: 响应时间(毫秒), null表示不可达
- `error`: 错误信息

**与知识库对齐**: ✅
- 知识库文档期望字段: http_status_code, availability, response_time
- 简化后完全匹配

---

## 接口路径简化

### 当前路径 (冗长版)

```
POST /api/v1/dns/resolve
POST /api/v1/connectivity/ping
POST /api/v1/connectivity/http-check
POST /api/v1/connectivity/port-scan
POST /api/v1/connectivity/traceroute
GET  /api/v1/devices/{id}/status
GET  /api/v1/devices/{id}/ports
```

### 简化后路径 (推荐版)

```
POST /dns/resolve
POST /ping/test
POST /http/check
POST /port/scan
POST /route/trace
GET  /device/{id}/status
GET  /device/{id}/ports
```

**简化收益**:
- 减少URL长度
- 移除冗余的/api/v1前缀
- 统一资源命名风格

---

## 统一响应格式

### 原则

所有接口采用扁平化响应结构,移除嵌套的`code`和`message`字段。

### 成功响应

```json
{
    "status": "success",
    // ... 具体数据字段
    "error": null
}
```

### 失败响应

```json
{
    "status": "failed",
    // ... 部分数据字段(如果有)
    "error": "具体错误信息"
}
```

**优势**:
- 减少嵌套层级
- 统一错误处理
- 简化前端解析

---

## 实施计划

### Phase 1: 更新接口定义 (1小时)

**文件**: `mock_services/enhanced_network_service.py`

**任务**:
1. 简化请求模型 - 移除冗余参数
2. 简化响应生成器 - 只返回核心字段
3. 更新路由路径 - 使用简化后的URL

**示例修改**:
```python
# 简化前
class DNSResolveRequest(BaseModel):
    domain: str = Field(..., description="要解析的域名")
    record_type: str = Field("A", description="DNS记录类型")
    dns_server: str = Field("auto", description="DNS服务器")
    timeout: int = Field(5, description="超时时间")

@app.post("/api/v1/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    return SmartDataGenerator.generate_dns_response(request.domain)

# 简化后
class DNSResolveRequest(BaseModel):
    domain: str

@app.post("/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    return SmartDataGenerator.generate_simplified_dns_response(request.domain)
```

### Phase 2: 更新数据生成器 (1小时)

**任务**:
1. 创建`generate_simplified_dns_response()`方法
2. 创建`generate_simplified_ping_response()`方法
3. 创建`generate_simplified_http_response()`方法

**示例**:
```python
@staticmethod
def generate_simplified_dns_response(domain: str) -> dict:
    """生成简化的DNS解析响应"""
    if "fail" in domain.lower():
        return {
            "status": "failed",
            "domain": domain,
            "resolved_ips": [],
            "primary_ip": None,
            "response_time": None,
            "error": "DNS resolution failed: domain not found"
        }
    
    ip_suffix = hash(domain) % 200 + 34
    primary_ip = f"93.184.216.{ip_suffix}"
    
    return {
        "status": "success",
        "domain": domain,
        "resolved_ips": [primary_ip, f"93.184.216.{ip_suffix + 1}"],
        "primary_ip": primary_ip,
        "response_time": random.randint(20, 100),
        "error": None
    }
```

### Phase 3: 更新API文档 (1小时)

**文件**: 创建新文档 `docs/NETWORK_API_SPECIFICATION.md`

**内容**:
- 简化后的接口规范
- 请求/响应示例
- 错误码说明
- 与知识库的对应关系

### Phase 4: 兼容性处理 (30分钟)

**方案**: 同时保留旧接口和新接口

```python
# 新接口(推荐)
@app.post("/dns/resolve")
async def dns_resolve_v2(request: SimplifiedDNSRequest):
    return generate_simplified_dns_response(request.domain)

# 旧接口(兼容)
@app.post("/api/v1/dns/resolve")
async def dns_resolve_v1(request: DNSResolveRequest):
    # 调用新接口
    return generate_simplified_dns_response(request.domain)
```

**优势**:
- 保持向后兼容
- 逐步迁移
- 降低风险

---

## 知识库文档更新

### 需要更新的文档

1. **`api_parsing_dns.md`**: 
   - 更新字段说明(移除冗余字段)
   - 更新示例响应

2. **`api_parsing_ping.md`**: 
   - 更新字段说明
   - 更新示例响应

3. **`api_parsing_http.md`**: 
   - 更新字段说明
   - 更新示例响应

4. **`diagnosis_flow_website.md`**: 
   - 更新API调用示例
   - 确保payload字段正确

### 更新原则

- 保持知识库与API实际返回字段完全一致
- 简化Ollama的理解难度
- 提高解析准确性

---

## 验证清单

简化完成后需要验证:

- [ ] DNS接口只需domain参数,返回5个核心字段
- [ ] Ping接口只需target参数,返回5个核心字段
- [ ] HTTP接口只需url参数,返回5个核心字段
- [ ] 所有接口使用扁平化响应格式
- [ ] 接口路径简化(/dns/resolve等)
- [ ] 旧接口保持兼容
- [ ] 知识库文档已更新
- [ ] API文档已更新

---

## 预期收益

### 参数简化

**简化前**: DNS接口需要4个参数  
**简化后**: DNS接口需要1个参数  
**减少**: 75%

### 返回字段简化

**简化前**: DNS接口返回10个字段  
**简化后**: DNS接口返回6个字段  
**减少**: 40%

### 开发效率

- 前端调用更简单(减少参数准备)
- Ollama解析更准确(字段减少)
- 维护成本降低(接口更简洁)

---

**预计总工作量**: 3.5小时  
**优先级**: 高(与知识库文档对齐的前提)
