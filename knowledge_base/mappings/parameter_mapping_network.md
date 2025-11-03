# 网络诊断参数映射规则

## 概述

本文档定义了网络诊断过程中,各个API调用之间的参数映射和传递规则。Ollama应根据前一步API的执行结果,自动提取和转换参数,生成后续步骤所需的API调用参数。

## 核心映射原则

1. **自动继承**: 后续步骤自动继承前序步骤的关键输出参数
2. **格式转换**: 根据目标API要求,自动进行参数格式转换
3. **智能提取**: 从复杂的JSON响应中提取关键业务字段
4. **上下文保持**: 确保诊断过程中的关键信息不丢失

## DNS解析 → Ping测试

### 映射关系表

| 源字段(DNS) | 目标字段(Ping) | 转换规则 | 说明 |
|------------|---------------|---------|------|
| primary_ip | target | 直接映射 | 使用主要IP作为ping目标 |
| resolved_ips[0] | target | 取数组第一个元素 | 如果primary_ip为空,使用第一个IP |
| domain | - | 保留在上下文 | 用于后续报告生成 |

### 映射示例

**DNS解析响应**:
```json
{
  "status": "success",
  "primary_ip": "192.168.1.100",
  "resolved_ips": ["192.168.1.100", "192.168.1.101"],
  "response_time": 23
}
```

**生成的Ping测试请求**:
```json
{
  "method": "POST",
  "endpoint": "/connectivity/ping",
  "payload": {
    "target": "192.168.1.100"
  }
}
```

### Ollama处理逻辑

```
步骤1: 检查DNS解析响应的status字段
步骤2: 如果成功,提取primary_ip字段
步骤3: 验证primary_ip不为空且格式有效
步骤4: 如果primary_ip为空,从resolved_ips数组提取第一个IP
步骤5: 构造Ping测试的API调用,target = primary_ip
步骤6: 将domain保留在上下文中,用于后续步骤
```

## Ping测试 → HTTP检查

### 映射关系表

| 源字段(Ping) | 目标字段(HTTP) | 转换规则 | 说明 |
|-------------|---------------|---------|------|
| target | url | IP转URL | 构造http://IP格式的URL |
| connectivity_status | - | 保留在上下文 | 用于决策分支判断 |
| avg_rtt | - | 保留在上下文 | 用于性能基线对比 |

### 映射示例

**Ping测试响应**:
```json
{
  "connectivity_status": "reachable",
  "packet_loss_rate": 0.0,
  "avg_rtt": 23.5,
  "target": "192.168.1.100"
}
```

**生成的HTTP检查请求**:
```json
{
  "method": "POST",
  "endpoint": "/connectivity/http-check",
  "payload": {
    "url": "http://192.168.1.100"
  }
}
```

### URL构造规则

1. **基本格式**: `http://{target}`
2. **带域名**: 如果上下文中有domain,优先使用 `http://{domain}`
3. **HTTPS**: 如果检测到443端口开放,使用 `https://{target}`
4. **带路径**: 如果用户提供了完整URL,保留路径部分

### Ollama处理逻辑

```
步骤1: 检查Ping响应的connectivity_status
步骤2: 如果状态为"reachable",继续HTTP检查
步骤3: 从上下文中获取domain(如果有)
步骤4: 如果有domain,使用http://{domain}构造URL
步骤5: 如果没有domain,使用http://{target}构造URL
步骤6: 将connectivity_status和avg_rtt保留在上下文
```

## Ping测试 → 路由跟踪

### 映射关系表

| 源字段(Ping) | 目标字段(Traceroute) | 转换规则 | 说明 |
|-------------|---------------------|---------|------|
| target | target | 直接映射 | 保持目标地址不变 |
| packet_loss_rate | - | 保留在上下文 | 用于问题分类 |
| avg_rtt | - | 保留在上下文 | 用于延迟对比 |

### 映射示例

**Ping测试响应**(连通性异常):
```json
{
  "connectivity_status": "partial",
  "packet_loss_rate": 0.25,
  "avg_rtt": 156.7,
  "target": "8.8.8.8"
}
```

**生成的Traceroute请求**:
```json
{
  "method": "POST",
  "endpoint": "/connectivity/traceroute",
  "payload": {
    "target": "8.8.8.8"
  }
}
```

### Ollama处理逻辑

```
步骤1: 检查packet_loss_rate是否在0.1到0.5之间
步骤2: 如果是,说明连通性异常,需要路由跟踪
步骤3: 直接使用原target参数
步骤4: 保留packet_loss_rate和avg_rtt用于后续分析
```

## DNS解析失败 → DNS服务器检查

### 映射关系表

| 源字段(DNS) | 目标字段(Ping DNS Server) | 转换规则 | 说明 |
|------------|--------------------------|---------|------|
| - | target | 系统配置获取 | 获取本地配置的DNS服务器IP |
| domain | - | 保留在上下文 | 记录原始域名 |
| error | - | 保留在上下文 | 记录错误信息 |

### 映射示例

**DNS解析响应**(失败):
```json
{
  "status": "failed",
  "error": "Timeout",
  "error_message": "DNS服务器响应超时"
}
```

**生成的DNS服务器检查请求**:
```json
{
  "method": "POST",
  "endpoint": "/connectivity/ping",
  "payload": {
    "target": "8.8.8.8"  // 系统配置的DNS服务器
  }
}
```

### Ollama处理逻辑

```
步骤1: 检查DNS解析是否失败(status != "success")
步骤2: 从系统配置中获取DNS服务器IP
步骤3: 构造对DNS服务器的ping测试请求
步骤4: 保留原始domain和error信息
```

## HTTP检查失败 → 端口扫描

### 映射关系表

| 源字段(HTTP) | 目标字段(Port Scan) | 转换规则 | 说明 |
|-------------|---------------------|---------|------|
| url | target | 提取主机部分 | 从URL中提取IP或域名 |
| - | ports | 固定值 | 默认扫描80和443端口 |

### 映射示例

**HTTP检查响应**(连接失败):
```json
{
  "error": "Connection refused",
  "error_message": "无法连接到目标服务器"
}
```

**生成的端口扫描请求**:
```json
{
  "method": "POST",
  "endpoint": "/connectivity/port-scan",
  "payload": {
    "target": "192.168.1.100",
    "ports": [80, 443]
  }
}
```

### Ollama处理逻辑

```
步骤1: 检查HTTP检查是否连接失败
步骤2: 从之前的上下文中获取target IP
步骤3: 构造端口扫描请求,扫描80和443端口
步骤4: 保留HTTP错误信息用于后续分析
```

## 复杂场景的参数传递

### 场景1: 多IP地址的连通性测试

当DNS解析返回多个IP时,需要对所有IP进行测试:

**DNS响应**:
```json
{
  "status": "success",
  "primary_ip": "104.16.132.229",
  "resolved_ips": ["104.16.132.229", "104.16.133.229", "104.16.134.229"]
}
```

**生成多个Ping请求**:
```json
[
  {
    "method": "POST",
    "endpoint": "/connectivity/ping",
    "payload": {"target": "104.16.132.229"}
  },
  {
    "method": "POST",
    "endpoint": "/connectivity/ping",
    "payload": {"target": "104.16.133.229"}
  },
  {
    "method": "POST",
    "endpoint": "/connectivity/ping",
    "payload": {"target": "104.16.134.229"}
  }
]
```

### Ollama处理逻辑

```
步骤1: 检查resolved_ips数组长度
步骤2: 如果长度>1,说明有多个IP需要测试
步骤3: 遍历resolved_ips数组
步骤4: 为每个IP生成独立的ping测试请求
步骤5: 收集所有ping结果,选择最佳IP继续后续步骤
```

### 场景2: 带域名和路径的HTTP检查

用户提供完整URL: `https://www.example.com/api/health`

**参数传递链**:
1. 提取domain: `www.example.com`
2. DNS解析: 查询`www.example.com`
3. Ping测试: 使用解析的IP
4. HTTP检查: 使用完整URL `https://www.example.com/api/health`

### Ollama处理逻辑

```
步骤1: 解析用户输入的URL,提取domain、protocol、path
步骤2: DNS解析domain获取IP
步骤3: Ping测试使用IP地址
步骤4: HTTP检查时,重新组装完整URL:
        protocol + "://" + domain + path
步骤5: 保留所有URL组成部分在上下文中
```

## 参数验证规则

### IP地址验证

```
有效的IPv4格式: 
- 四段数字,用.分隔
- 每段范围0-255
- 示例: 192.168.1.100

有效的IPv6格式:
- 八组十六进制数,用:分隔
- 可以使用::表示连续的0
- 示例: 2001:db8::1

验证失败时:
- 不要继续后续API调用
- 返回错误提示"IP地址格式无效"
```

### URL验证

```
有效的URL格式:
- 必须包含协议(http://或https://)
- 必须包含主机名或IP地址
- 路径和查询参数可选
- 示例: http://example.com/path?query=value

自动修正:
- 如果缺少协议,默认添加http://
- 示例: example.com → http://example.com
```

### 端口号验证

```
有效的端口范围: 1-65535

常用端口:
- HTTP: 80
- HTTPS: 443
- DNS: 53
- SSH: 22

验证失败时:
- 使用默认端口(HTTP:80, HTTPS:443)
```

## 上下文信息结构

在整个诊断流程中,上下文应该包含以下结构:

```json
{
  "original_problem": "用户报告的原始问题描述",
  "target_info": {
    "domain": "www.example.com",
    "url": "http://www.example.com",
    "protocol": "http",
    "path": "/"
  },
  "dns_result": {
    "primary_ip": "192.168.1.100",
    "resolved_ips": ["192.168.1.100"],
    "response_time": 23
  },
  "ping_result": {
    "connectivity_status": "reachable",
    "packet_loss_rate": 0.0,
    "avg_rtt": 12.3
  },
  "http_result": {
    "status_code": 200,
    "response_time": 145
  },
  "diagnosis_history": [
    {"step": "dns_resolve", "status": "success", "timestamp": "..."},
    {"step": "ping_test", "status": "success", "timestamp": "..."},
    {"step": "http_check", "status": "success", "timestamp": "..."}
  ]
}
```

## 参数映射检查清单

Ollama在生成每个API调用前,应该检查:

- ✅ 目标API的必需参数是否都已提供
- ✅ 参数值的格式是否符合要求
- ✅ 参数值是否从正确的前序步骤提取
- ✅ 是否需要进行格式转换
- ✅ 上下文信息是否完整保留
- ✅ 敏感信息是否已脱敏

## 错误处理

### 参数缺失处理

```
如果必需参数无法从前序步骤提取:
1. 检查上下文中是否有备用来源
2. 使用合理的默认值(如果适用)
3. 向用户请求输入缺失参数
4. 如果无法获取,终止该分支诊断
```

### 参数格式错误处理

```
如果提取的参数格式不正确:
1. 尝试自动格式转换
2. 如果转换失败,记录错误
3. 使用备用参数或跳过该步骤
4. 在诊断报告中说明参数问题
```

## 注意事项

1. **参数优先级**: 用户明确提供的参数 > 前序步骤提取的参数 > 系统默认值
2. **安全性**: 敏感信息(如IP地址、域名)应该在日志中脱敏
3. **完整性**: 确保参数映射链不中断,每一步都能获得所需参数
4. **灵活性**: 支持手动覆盖自动提取的参数
5. **追溯性**: 记录每个参数的来源,便于问题追踪
