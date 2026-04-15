# Web网站故障排查用例示例

## 案例背景

**用户反馈**："我们公司的官网 www.company.com 无法访问了，客户都在抱怨，请帮忙紧急排查！"

**场景描述**：
- 网站：www.company.com
- 问题：无法访问
- 影响：客户业务受影响
- 紧急度：高

## 级联自动诊断流程

### 步骤1：DNS解析检查（自动执行）

**AI分析**：首先需要确认域名解析是否正常，这是网站访问的第一步。

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/dns/resolve",
  "parameters": {
    "domain": "www.company.com",
    "record_type": "A",
    "dns_server": "8.8.8.8"
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "domain": "www.company.com",
    "resolved_ips": ["203.123.45.67", "203.123.45.68"],
    "primary_ip": "203.123.45.67",
    "response_time_ms": 45
  }
}
```

**AI分析**：DNS解析正常，得到了主要IP地址 203.123.45.67，现在检查该IP的连通性。

---

### 步骤2：基本连通性测试（自动执行 - 基于步骤1结果）

**参数动态设置**：
- `target`: 从步骤1的 `primary_ip` 字段自动获取：`203.123.45.67`

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/connectivity/ping",
  "parameters": {
    "target": "${previous_result.data.primary_ip}",  // 动态参数
    "count": 5,
    "timeout": 3
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "target": "203.123.45.67",
    "connectivity_status": "unreachable",
    "packet_loss_rate": 1.0,
    "packets_sent": 5,
    "packets_received": 0,
    "packet_loss": "100%"
  }
}
```

**AI分析**：服务器完全不可达，丢包率100%。这表明可能是网络路径问题，需要进行路由跟踪分析。

---

### 步骤3：路由跟踪分析（自动执行 - 基于步骤2结果）

**触发条件**：步骤2中 `connectivity_status == "unreachable"`

**参数动态设置**：
- `target`: 继承步骤2的目标IP

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/connectivity/traceroute",
  "parameters": {
    "target": "${previous_result.data.target}",  // 动态参数
    "max_hops": 30,
    "timeout": 3
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "target": "203.123.45.67",
    "reached_target": false,
    "total_hops": 8,
    "hops": [
      {"hop": 1, "ip": "192.168.1.1", "avg_rtt": 1.2, "status": "success"},
      {"hop": 2, "ip": "10.0.0.1", "avg_rtt": 5.4, "status": "success"},
      {"hop": 3, "ip": "172.16.1.1", "avg_rtt": 15.2, "status": "success"},
      {"hop": 4, "ip": null, "avg_rtt": null, "status": "timeout"},
      {"hop": 5, "ip": null, "avg_rtt": null, "status": "timeout"}
    ],
    "bottleneck_hop": {
      "hop_number": 3,
      "ip": "172.16.1.1",
      "reason": "last_reachable_hop"
    }
  }
}
```

**AI分析**：路由跟踪显示在第3跳后开始超时，最后可达的跳点是 172.16.1.1。这可能是ISP或中间网络设备的问题。让我检查一下是否是DNS服务器问题。

---

### 步骤4：备用DNS服务器测试（自动执行 - 智能决策）

**AI决策逻辑**：既然网络路径有问题，可能是DNS服务器选择的问题，尝试用不同的DNS服务器重新解析。

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/dns/resolve",
  "parameters": {
    "domain": "www.company.com",
    "record_type": "A",
    "dns_server": "1.1.1.1"  // 使用Cloudflare DNS
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "domain": "www.company.com",
    "resolved_ips": ["198.51.100.10", "198.51.100.11"],
    "primary_ip": "198.51.100.10",
    "response_time_ms": 32
  }
}
```

**AI分析**：发现了不同的解析结果！不同DNS服务器返回了不同的IP地址。这表明可能存在DNS缓存污染或CDN配置问题。让我测试这个新IP的连通性。

---

### 步骤5：新IP连通性测试（自动执行 - 基于步骤4结果）

**参数动态设置**：
- `target`: 从步骤4的新 `primary_ip` 字段获取

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/connectivity/ping",
  "parameters": {
    "target": "${previous_result.data.primary_ip}",  // 新的IP地址
    "count": 5
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "target": "198.51.100.10",
    "connectivity_status": "fully_reachable",
    "packet_loss_rate": 0.0,
    "avg_rtt": 45.6,
    "packets_sent": 5,
    "packets_received": 5
  }
}
```

**AI分析**：新IP地址完全可达！这证实了DNS解析问题。现在检查Web服务是否正常。

---

### 步骤6：Web服务可用性检查（自动执行 - 基于步骤5结果）

**参数动态设置**：
- `url`: 基于可达的IP构造HTTP URL

**自动执行**：
```json
{
  "action_type": "auto",
  "api_endpoint": "/api/v1/connectivity/http-check",
  "parameters": {
    "url": "http://${previous_result.data.target}",  // 使用可达的IP
    "method": "GET",
    "timeout": 10,
    "follow_redirects": true
  }
}
```

**执行结果**：
```json
{
  "status": "success",
  "data": {
    "url": "http://198.51.100.10",
    "final_url": "https://www.company.com",
    "status_code": 200,
    "availability_status": "fully_available",
    "response_time": 850,
    "ssl_info": {
      "enabled": true,
      "certificate_valid": true
    }
  }
}
```

**AI分析**：Web服务完全正常！网站可以正常访问。问题确认是DNS解析导致的。

---

## 问题总结与解决建议

### 问题根因
通过级联自动诊断，确定问题是**DNS解析不一致**：
- Google DNS (8.8.8.8) 返回的IP `203.123.45.67` 不可达
- Cloudflare DNS (1.1.1.1) 返回的IP `198.51.100.10` 可达且服务正常

### 可能原因
1. **DNS缓存污染**：某些DNS服务器缓存了过期的IP地址
2. **CDN配置问题**：CDN节点配置不一致
3. **DNS记录更新延迟**：DNS记录更新在不同服务商之间传播延迟

### 解决方案

**立即措施**：
1. 清理DNS缓存：`ipconfig /flushdns`（Windows）或 `sudo systemctl flush-dns`（Linux）
2. 临时使用可靠DNS服务器：设置DNS为 1.1.1.1 或 8.8.4.4

**长期措施**：
1. 检查CDN配置，确保所有节点正常
2. 联系DNS服务商确认记录正确性
3. 实施DNS监控，及时发现解析异常
4. 配置多个DNS服务商，提高容错性

## 自动化诊断价值体现

### 效率提升
- **传统方式**：人工逐步检查，可能需要30-60分钟
- **自动化方式**：6个步骤级联执行，总耗时约2-3分钟

### 准确性提升
- 避免人工遗漏关键检查点
- 自动化参数传递，减少配置错误
- 多维度交叉验证，提高诊断准确性

### 知识沉淀
- 诊断过程自动记录，形成可复用的知识库
- 问题模式识别，持续优化诊断流程

## 参数动态设置总结

在这个案例中，体现了多种参数动态设置场景：

1. **简单字段传递**：`${previous_result.data.primary_ip}`
2. **条件判断执行**：基于 `connectivity_status` 决定下一步操作
3. **智能路径选择**：AI根据中间结果智能选择诊断路径
4. **多步骤参数传递**：参数在多个步骤间传递和演化

这种级联自动执行模式大大提高了故障诊断的效率和准确性，实现了真正的智能化运维。