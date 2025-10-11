# Ping连通性测试结果解析指导

## API接口信息
- **接口名称**: 网络连通性测试(Ping)
- **HTTP方法**: POST
- **API路径**: /connectivity/ping
- **用途**: 测试与目标IP地址的网络连通性,评估网络链路质量

## 成功状态识别规则

### 成功标识判断
当API返回的结果中包含`connectivity_status`字段,且该字段不为空时,表示ping测试已执行完成(无论连通与否都是"执行成功")。

成功执行的典型响应:
```json
{
  "connectivity_status": "reachable",
  "packet_loss_rate": 0.0,
  "avg_rtt": 23.5,
  "min_rtt": 20.1,
  "max_rtt": 28.3
}
```

### 关键信息提取

测试完成后,必须保留以下信息用于后续步骤:

1. **connectivity_status** (连通状态)
   - 用途: 判断网络可达性的核心依据
   - 可能值: "reachable"(可达), "partial"(部分可达), "unreachable"(不可达)
   - 数据类型: 字符串

2. **packet_loss_rate** (丢包率)
   - 用途: 网络稳定性判断指标
   - 数据类型: 浮点数(0.0-1.0之间)
   - 示例: 0.0表示无丢包, 0.5表示50%丢包率

3. **avg_rtt** (平均往返时延)
   - 用途: 网络响应速度评估
   - 数据类型: 浮点数(毫秒)
   - 示例: 23.5

4. **target** (目标地址)
   - 用途: 记录测试目标,用于后续HTTP检查
   - 数据类型: 字符串
   - 示例: "192.168.1.100"

## 连通性评估规则

### 连通状态分类

根据`packet_loss_rate`和`connectivity_status`判断连通性:

1. **完全可达** (Fully Reachable)
   - 条件: packet_loss_rate ≤ 0.1 (丢包率≤10%)
   - 状态: "reachable"
   - 描述: 网络连通性正常,链路质量良好

2. **部分可达** (Partially Reachable)
   - 条件: 0.1 < packet_loss_rate ≤ 0.5 (10% < 丢包率 ≤ 50%)
   - 状态: "partial"
   - 描述: 网络连通但不稳定,存在丢包现象

3. **完全不可达** (Unreachable)
   - 条件: packet_loss_rate > 0.5 或 connectivity_status = "unreachable"
   - 状态: "unreachable"
   - 描述: 网络连接中断或严重故障

### 性能评估规则

根据`avg_rtt`字段评估网络性能:

- **优秀**: avg_rtt < 50ms
  - 描述: "网络响应速度优秀"
  - 质量等级: A级

- **良好**: 50ms ≤ avg_rtt < 200ms
  - 描述: "网络响应速度良好"
  - 质量等级: B级

- **一般**: 200ms ≤ avg_rtt < 500ms
  - 描述: "网络响应速度一般"
  - 质量等级: C级

- **较差**: avg_rtt ≥ 500ms
  - 描述: "网络延迟较高,可能影响使用体验"
  - 质量等级: D级

## 失败状态识别规则

### 测试执行失败

如果满足以下任一条件,则表示ping测试本身执行失败:
- 返回包含`error`或`error_message`字段
- `connectivity_status`字段缺失或为null
- 返回HTTP状态码不是200

失败响应示例:
```json
{
  "error": "Invalid target",
  "error_message": "目标地址格式无效"
}
```

### 错误分类

根据错误信息进行分类:

1. **目标地址无效**
   - 错误标识: "Invalid target", "Invalid IP address"
   - 错误描述: 目标地址格式不正确
   - 后续建议: 验证IP地址格式,确认DNS解析是否正确

2. **网络接口错误**
   - 错误标识: "Network interface error"
   - 错误描述: 本地网络接口存在问题
   - 后续建议: 检查本地网络配置和网卡状态

3. **权限不足**
   - 错误标识: "Permission denied"
   - 错误描述: 没有执行ping测试的权限
   - 后续建议: 检查系统权限配置

## 下一步决策指导

### 连通性正常时的决策路径

当连通性正常(packet_loss_rate ≤ 0.1)时:
1. **继续步骤**: 执行HTTP服务检查
2. **使用参数**: 将`target`参数用于构造HTTP请求URL
3. **操作描述**: 测试HTTP服务是否正常响应

### 连通性异常时的决策路径

根据不同的连通性状态,选择不同的处理路径:

1. **部分可达** (0.1 < packet_loss_rate ≤ 0.5)
   - 跳转至: "路由路径分析"步骤
   - 目的: 查找网络路径中的瓶颈点
   - 参数: target地址

2. **完全不可达** (packet_loss_rate > 0.5)
   - 跳转至: "网络设备状态检查"步骤
   - 目的: 检查网关、交换机等网络设备状态
   - 参数: 本地网络配置信息

3. **延迟过高** (avg_rtt ≥ 500ms但可达)
   - 跳转至: "路由跟踪分析"步骤
   - 目的: 定位延迟产生的具体位置
   - 参数: target地址

## 用户友好的结果描述

### 连通性正常时的描述模板

```
✅ 网络连通性测试通过

目标地址: {target}
连通状态: 完全可达
丢包率: {packet_loss_rate * 100}%
平均延迟: {avg_rtt}毫秒
性能评级: {性能等级}

网络连接正常,可以继续进行HTTP服务检查。
```

### 连通性异常时的描述模板

```
⚠️ 网络连通性异常

目标地址: {target}
连通状态: {连通状态描述}
丢包率: {packet_loss_rate * 100}%
平均延迟: {avg_rtt}毫秒

问题分析:
{根据丢包率和延迟给出的具体分析}

建议操作:
{根据问题类型提供的具体建议}
```

### 完全不可达时的描述模板

```
❌ 网络连接失败

目标地址: {target}
连通状态: 完全不可达
丢包率: {packet_loss_rate * 100}%

可能原因:
1. 目标主机已关机或网络接口禁用
2. 防火墙阻止了ICMP数据包
3. 网络设备(交换机、路由器)故障
4. 网络线路中断

将进行网络设备状态检查以定位问题。
```

## 参数映射转换规则

### 传递到下一步的参数

当连通性测试完成后,以下参数需要传递给后续步骤:

| 当前步骤字段 | 映射到下一步 | 目标参数名 | 用途说明 |
|-------------|-------------|-----------|---------|
| target | HTTP检查 | url_host | 构造HTTP请求URL的主机部分 |
| target | 路由跟踪 | target | traceroute的目标地址 |
| connectivity_status | 决策分支 | network_status | 判断下一步操作类型 |
| avg_rtt | 性能分析 | baseline_rtt | 网络延迟基线 |

### 参数格式转换

如果需要格式转换,遵循以下规则:

1. **IP地址到HTTP URL转换**
   - 原始值: "192.168.1.100"
   - 转换后: "http://192.168.1.100"

2. **丢包率格式化**
   - 原始值: 0.15
   - 转换后: "15%"

3. **延迟时间格式化**
   - 原始值: 123.45
   - 转换后: "123.5ms" (保留一位小数)

## AI分析提示词模板

当Ollama接收到Ping测试结果时,应该使用以下思考流程:

```
第一步: 检查是否存在error字段,如果有则处理错误
第二步: 读取connectivity_status和packet_loss_rate字段
第三步: 根据丢包率判断连通性等级(完全可达/部分可达/不可达)
第四步: 读取avg_rtt字段,评估网络性能等级
第五步: 根据连通性状态决定下一步操作
第六步: 生成用户友好的测试结果描述

连通性正常(丢包率≤10%):
  - 准备HTTP服务检查参数(url = "http://" + target)
  - 返回继续下一步的指令

连通性异常(丢包率>10%且≤50%):
  - 准备路由跟踪参数(target = target)
  - 返回跳转到路由分析的指令

连接失败(丢包率>50%):
  - 返回跳转到设备状态检查的指令
  - 提供故障排查建议
```

## 常见场景处理示例

### 场景1: 连通性正常,低延迟

**API响应**:
```json
{
  "connectivity_status": "reachable",
  "packet_loss_rate": 0.0,
  "avg_rtt": 12.3,
  "min_rtt": 10.5,
  "max_rtt": 15.8,
  "target": "192.168.1.100"
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "connectivity_level": "fully_reachable",
  "performance_grade": "A",
  "extracted_info": {
    "target": "192.168.1.100",
    "connectivity_status": "reachable",
    "packet_loss_rate": 0.0,
    "avg_rtt": 12.3
  },
  "next_step": {
    "action": "http_service_check",
    "parameters": {
      "url": "http://192.168.1.100"
    }
  },
  "user_message": "✅ 网络连通性测试通过。目标地址可达,无丢包,平均延迟12.3ms(优秀)。将继续检查HTTP服务。"
}
```

### 场景2: 连通但有丢包

**API响应**:
```json
{
  "connectivity_status": "partial",
  "packet_loss_rate": 0.25,
  "avg_rtt": 156.7,
  "min_rtt": 120.3,
  "max_rtt": 245.9,
  "target": "8.8.8.8"
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "connectivity_level": "partially_reachable",
  "performance_grade": "C",
  "extracted_info": {
    "target": "8.8.8.8",
    "connectivity_status": "partial",
    "packet_loss_rate": 0.25,
    "avg_rtt": 156.7
  },
  "next_step": {
    "action": "traceroute_analysis",
    "parameters": {
      "target": "8.8.8.8"
    }
  },
  "user_message": "⚠️ 网络连通性异常。目标地址部分可达,丢包率25%,平均延迟156.7ms。将进行路由路径分析以定位问题。"
}
```

### 场景3: 完全不可达

**API响应**:
```json
{
  "connectivity_status": "unreachable",
  "packet_loss_rate": 1.0,
  "avg_rtt": null,
  "min_rtt": null,
  "max_rtt": null,
  "target": "192.168.10.50"
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "connectivity_level": "unreachable",
  "performance_grade": "F",
  "extracted_info": {
    "target": "192.168.10.50",
    "connectivity_status": "unreachable",
    "packet_loss_rate": 1.0
  },
  "next_step": {
    "action": "check_network_devices",
    "description": "检查网络设备状态和配置"
  },
  "user_message": "❌ 网络连接失败。目标地址完全不可达(100%丢包)。可能原因: 主机关机、防火墙阻止、网络设备故障。将检查网络设备状态。"
}
```

### 场景4: 延迟过高但可达

**API响应**:
```json
{
  "connectivity_status": "reachable",
  "packet_loss_rate": 0.05,
  "avg_rtt": 678.9,
  "min_rtt": 520.3,
  "max_rtt": 890.5,
  "target": "180.101.49.11"
}
```

**Ollama解析结果**:
```json
{
  "success": true,
  "connectivity_level": "fully_reachable",
  "performance_grade": "D",
  "extracted_info": {
    "target": "180.101.49.11",
    "connectivity_status": "reachable",
    "packet_loss_rate": 0.05,
    "avg_rtt": 678.9
  },
  "next_step": {
    "action": "traceroute_analysis",
    "parameters": {
      "target": "180.101.49.11"
    },
    "reason": "high_latency"
  },
  "user_message": "⚠️ 网络连通但延迟过高。目标地址可达,丢包率5%,但平均延迟高达678.9ms。将进行路由跟踪以定位延迟来源。"
}
```

## 综合评估规则

### 网络质量综合判断

同时考虑丢包率和延迟,进行综合评估:

| 丢包率 | 延迟 | 综合评级 | 下一步操作 |
|--------|------|---------|-----------|
| ≤10% | <50ms | 优秀 | 继续HTTP检查 |
| ≤10% | 50-200ms | 良好 | 继续HTTP检查 |
| ≤10% | ≥200ms | 可用但延迟高 | 路由跟踪分析 |
| 10-50% | 任意 | 不稳定 | 路由路径分析 |
| >50% | 任意 | 不可用 | 设备状态检查 |

## 注意事项

1. packet_loss_rate是0.0到1.0之间的小数,需要转换成百分比显示
2. avg_rtt单位为毫秒,显示时需要明确说明
3. 某些防火墙会阻止ICMP包,导致ping失败但服务实际可用
4. 在丢包率接近临界值时,应该综合考虑延迟等其他因素
5. null值的avg_rtt表示完全不可达,没有收到任何响应包
