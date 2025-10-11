# DNS解析结果解析指导

## API接口信息
- **接口名称**: DNS解析查询
- **HTTP方法**: POST
- **API路径**: /dns/resolve
- **用途**: 查询域名的DNS解析记录,获取对应的IP地址列表

## 成功状态识别规则

### 成功标识判断
当API返回的结果中`status`字段值为`"success"`,且`resolved_ips`数组不为空时,表示DNS解析成功。

成功状态的典型响应:
```json
{
  "status": "success",
  "primary_ip": "93.184.216.34",
  "resolved_ips": ["93.184.216.34", "93.184.216.35"],
  "response_time": 45
}
```

### 关键信息提取

成功解析时,必须保留以下信息用于后续步骤:

1. **primary_ip** (主要IP地址)
   - 用途: 作为ping测试的目标地址
   - 数据类型: 字符串
   - 示例: "93.184.216.34"

2. **resolved_ips** (完整IP列表)
   - 用途: 用于多IP地址的连通性分析
   - 数据类型: 字符串数组
   - 示例: ["93.184.216.34", "93.184.216.35"]

3. **response_time** (DNS响应时间)
   - 用途: 用于DNS服务性能评估
   - 数据类型: 整数(毫秒)
   - 示例: 45

## 失败状态识别规则

### 失败标识判断

如果满足以下任一条件,则表示DNS解析失败:
- `status`字段不等于`"success"`
- `resolved_ips`字段为空数组或不存在
- 返回包含`error`或`error_message`字段

失败状态的典型响应:
```json
{
  "status": "failed",
  "error": "Domain not found",
  "error_message": "无法解析域名,域名不存在或DNS服务器无响应"
}
```

### 错误分类

根据错误信息进行分类:

1. **域名不存在错误**
   - 错误标识: "Domain not found", "NXDOMAIN"
   - 错误描述: 域名在DNS系统中不存在
   - 后续建议: 检查域名拼写,确认域名是否正确注册

2. **DNS服务器超时**
   - 错误标识: "Timeout", "DNS server timeout"
   - 错误描述: DNS服务器未在规定时间内响应
   - 后续建议: 检查DNS服务器可达性,尝试更换DNS服务器

3. **网络连接错误**
   - 错误标识: "Network error", "Connection failed"
   - 错误描述: 无法连接到DNS服务器
   - 后续建议: 检查本地网络连接,验证DNS服务器配置

## 下一步决策指导

### 成功时的决策路径

当DNS解析成功时:
1. **继续步骤**: 执行网络连通性测试
2. **使用参数**: 将提取的`primary_ip`作为ping测试的目标地址
3. **操作描述**: 使用ping命令测试与目标IP地址的网络连通性

### 失败时的决策路径

根据不同的失败原因,选择不同的处理路径:

1. **域名不存在** → 跳转至"域名有效性验证"步骤
2. **DNS服务器超时** → 跳转至"DNS服务器可达性检查"步骤
3. **网络连接错误** → 跳转至"本地网络连接检查"步骤

## 用户友好的结果描述

### 成功时的描述模板

```
✅ DNS解析成功

域名已成功解析为IP地址:
- 主要IP: {primary_ip}
- 全部IP: {resolved_ips列表}
- 响应时间: {response_time}毫秒

DNS服务运行正常,可以继续进行网络连通性测试。
```

### 失败时的描述模板

```
❌ DNS解析失败

错误类型: {错误分类}
错误描述: {error_message}

建议操作:
{根据错误类型提供的具体建议}
```

## 参数映射转换规则

### 传递到下一步的参数

当执行成功时,以下参数需要传递给后续步骤:

| 当前步骤字段 | 映射到下一步 | 目标参数名 | 用途说明 |
|-------------|-------------|-----------|---------|
| primary_ip | ping测试 | target | ping测试的目标IP地址 |
| domain | HTTP检查 | url_domain | 构造HTTP请求URL的域名部分 |
| resolved_ips | 连通性分析 | ip_list | 多IP连通性对比测试 |

### 参数格式转换

如果需要格式转换,遵循以下规则:

1. **IP地址到URL转换**
   - 原始值: "93.184.216.34"
   - 转换后: "http://93.184.216.34"

2. **域名到URL转换**
   - 原始值: "www.example.com"
   - 转换后: "http://www.example.com"

## AI分析提示词模板

当Ollama接收到DNS解析结果时,应该使用以下思考流程:

```
第一步: 检查status字段,判断解析是否成功
第二步: 如果成功,提取primary_ip和resolved_ips字段
第三步: 记录response_time用于性能评估
第四步: 准备下一步ping测试的参数(target = primary_ip)
第五步: 生成用户友好的成功描述

如果失败:
第一步: 读取error_message字段,识别错误类型
第二步: 根据错误类型选择对应的分支路径
第三步: 生成用户友好的错误描述和建议
第四步: 返回跳转到的下一个诊断步骤
```

## 常见场景处理示例

### 场景1: 单IP地址解析成功

**API响应**:
```json
{
  "status": "success",
  "primary_ip": "192.168.1.100",
  "resolved_ips": ["192.168.1.100"],
  "response_time": 23
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "extracted_info": {
    "primary_ip": "192.168.1.100",
    "resolved_ips": ["192.168.1.100"],
    "response_time": 23
  },
  "next_step": {
    "action": "ping_test",
    "parameters": {
      "target": "192.168.1.100"
    }
  },
  "user_message": "DNS解析成功,域名解析为IP: 192.168.1.100,响应时间: 23毫秒。现在将测试网络连通性。"
}
```

### 场景2: 多IP地址解析成功

**API响应**:
```json
{
  "status": "success",
  "primary_ip": "104.16.132.229",
  "resolved_ips": ["104.16.132.229", "104.16.133.229"],
  "response_time": 18
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "extracted_info": {
    "primary_ip": "104.16.132.229",
    "resolved_ips": ["104.16.132.229", "104.16.133.229"],
    "response_time": 18
  },
  "next_step": {
    "action": "ping_test",
    "parameters": {
      "target": "104.16.132.229"
    }
  },
  "user_message": "DNS解析成功,域名解析为多个IP地址(主要IP: 104.16.132.229),响应时间: 18毫秒。将对主要IP进行连通性测试。"
}
```

### 场景3: 域名不存在

**API响应**:
```json
{
  "status": "failed",
  "error": "NXDOMAIN",
  "error_message": "域名不存在"
}
```

**Ollama解析结果**:
```json
{
  "success": false,
  "error_type": "domain_not_found",
  "error_message": "域名不存在",
  "next_step": {
    "action": "verify_domain_validity",
    "description": "检查域名拼写和注册状态"
  },
  "user_message": "❌ DNS解析失败: 域名不存在。请检查域名拼写是否正确,或确认域名是否已正确注册。"
}
```

### 场景4: DNS服务器超时

**API响应**:
```json
{
  "status": "failed",
  "error": "Timeout",
  "error_message": "DNS服务器响应超时"
}
```

**Ollama解析结果**:
```json
{
  "success": false,
  "error_type": "dns_timeout",
  "error_message": "DNS服务器响应超时",
  "next_step": {
    "action": "check_dns_server_connectivity",
    "description": "检查DNS服务器可达性"
  },
  "user_message": "❌ DNS解析失败: DNS服务器响应超时。将检查DNS服务器的网络可达性。"
}
```

## 性能评估规则

根据`response_time`字段评估DNS服务性能:

- **优秀**: response_time < 50ms
  - 描述: "DNS解析速度优秀"
- **良好**: 50ms ≤ response_time < 100ms
  - 描述: "DNS解析速度良好"
- **一般**: 100ms ≤ response_time < 200ms
  - 描述: "DNS解析速度一般"
- **较慢**: response_time ≥ 200ms
  - 描述: "DNS解析速度较慢,可能影响访问体验"

## 注意事项

1. 所有IP地址必须验证格式有效性
2. resolved_ips数组可能包含IPv4和IPv6地址,需要区分处理
3. primary_ip通常是resolved_ips中的第一个IPv4地址
4. response_time单位为毫秒,需要在显示时明确说明
5. 错误信息应该对用户友好,避免技术术语
