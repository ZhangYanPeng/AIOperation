# 网络诊断上下文管理指导

## 概述

本文档指导Ollama如何在网络诊断过程中管理上下文信息,包括信息提取、压缩、传递和存储策略。上下文管理的目标是在保持诊断连续性的同时,避免信息过载和性能下降。

## 上下文管理原则

### 1. 关键信息优先
只保留对决策和后续步骤有价值的信息,删除技术细节和调试信息。

### 2. 结构化存储
使用统一的JSON结构存储上下文,便于检索和传递。

### 3. 分层压缩
根据信息的重要性和时效性,采用不同的压缩策略。

### 4. 动态调整
根据诊断进展和上下文大小,动态调整保留策略。

## 关键信息识别规则

### DNS解析步骤的关键信息

**必须保留**:
- `primary_ip`: 主要IP地址 - 用于后续连通性测试
- `domain`: 原始域名 - 用于报告生成和HTTP检查
- `status`: 解析状态 - 用于决策分支判断

**可以保留**:
- `response_time`: DNS响应时间 - 用于性能评估(如果需要)
- `resolved_ips`: 所有解析的IP - 用于多IP场景

**应该删除**:
- `query_id`: 查询ID - 技术调试信息
- `dns_server_used`: 使用的DNS服务器 - 除非出现DNS故障
- `detailed_records`: 详细DNS记录 - 原始技术数据

### Ping测试步骤的关键信息

**必须保留**:
- `connectivity_status`: 连通状态 - 核心决策依据
- `packet_loss_rate`: 丢包率 - 网络质量关键指标
- `target`: 目标地址 - 用于后续步骤

**可以保留**:
- `avg_rtt`: 平均延迟 - 性能评估依据

**应该删除**:
- `individual_ping_results`: 单次ping详情 - 冗余数据
- `min_rtt`, `max_rtt`: 最小最大延迟 - 非关键统计数据
- `std_deviation`: 标准差 - 统计细节
- `test_timestamps`: 测试时间戳 - 调试信息

### HTTP服务检查步骤的关键信息

**必须保留**:
- `status_code`: HTTP状态码 - 核心决策依据
- `availability_status`: 可用性状态 - 服务状态判断

**可以保留**:
- `response_time`: 响应时间 - 性能评估
- `ssl_info`: SSL证书信息 - 安全性评估(如果relevant)

**应该删除**:
- `content_length`: 内容长度 - 技术细节
- `response_headers`: 响应头 - 详细技术数据
- `content_preview`: 内容预览 - 冗余数据

## 上下文结构定义

### 标准上下文结构

```json
{
  "session_id": "唯一会话标识",
  "problem_description": "用户报告的原始问题",
  "current_step": "当前执行的步骤名称",
  "target_info": {
    "domain": "目标域名",
    "primary_ip": "主要IP地址",
    "url": "完整URL(如果有)"
  },
  "diagnosis_state": {
    "dns_resolved": true,
    "network_reachable": true,
    "service_available": false
  },
  "step_results": {
    "dns_resolve": {
      "status": "success",
      "primary_ip": "192.168.1.100",
      "response_time": 23
    },
    "ping_test": {
      "connectivity_status": "reachable",
      "packet_loss_rate": 0.0,
      "avg_rtt": 12.3
    }
  },
  "next_action": {
    "action_type": "http_check",
    "parameters": {
      "url": "http://192.168.1.100"
    }
  },
  "diagnosis_path": [
    "dns_resolve",
    "ping_test",
    "http_check"
  ]
}
```

### 压缩后的上下文结构

当上下文超过限制时,使用压缩版本:

```json
{
  "session_id": "sess_12345",
  "problem": "网站无法访问",
  "current": "http_check",
  "target": {
    "domain": "example.com",
    "ip": "192.168.1.100"
  },
  "state": {
    "dns": "✓",
    "ping": "✓",
    "http": "pending"
  },
  "last_result": {
    "step": "ping_test",
    "status": "success",
    "key_data": {
      "connectivity": "reachable",
      "rtt": 12.3
    }
  },
  "next": {
    "action": "http_check",
    "params": {"url": "http://192.168.1.100"}
  }
}
```

## 信息提取模式

### 模式1: 成功状态提取

当API调用成功时:

```
提取策略:
1. 提取status/success标识字段
2. 提取核心业务结果字段(如primary_ip, status_code)
3. 提取关键性能指标(如response_time, avg_rtt)
4. 忽略所有调试和技术细节字段
5. 忽略时间戳和ID类字段(除非需要追踪)
```

**示例**:

原始DNS响应(200行):
```json
{
  "query_id": "dns_20240115_140000_001",
  "timestamp": "2024-01-15T14:00:00.123Z",
  "server_used": "8.8.8.8",
  "query_type": "A",
  "status": "success",
  "primary_ip": "192.168.1.100",
  "resolved_ips": ["192.168.1.100", "192.168.1.101"],
  "ttl": 300,
  "response_time_ms": 23,
  "cache_hit": false,
  "detailed_records": [...]
}
```

提取后的上下文(3行):
```json
{
  "status": "success",
  "primary_ip": "192.168.1.100",
  "response_time": 23
}
```

### 模式2: 失败状态提取

当API调用失败时:

```
提取策略:
1. 提取error/failure标识
2. 提取错误类型和错误消息
3. 保留失败步骤的名称
4. 记录失败时的目标参数
5. 忽略技术堆栈和详细错误信息
```

**示例**:

原始错误响应:
```json
{
  "status": "failed",
  "error_code": "DNS_TIMEOUT",
  "error_message": "DNS服务器响应超时",
  "details": "Connection to 8.8.8.8:53 timed out after 5000ms",
  "stack_trace": [...]
}
```

提取后的上下文:
```json
{
  "status": "failed",
  "error": "DNS_TIMEOUT",
  "message": "DNS服务器响应超时"
}
```

## 上下文压缩策略

### 策略1: 摘要提取

保留核心字段,删除详细数据:

**压缩前** (100KB):
```json
{
  "ping_results": {
    "packets_sent": 10,
    "packets_received": 10,
    "packet_loss_rate": 0.0,
    "min_rtt": 10.5,
    "max_rtt": 15.8,
    "avg_rtt": 12.3,
    "std_dev": 1.2,
    "individual_results": [
      {"seq": 1, "ttl": 64, "time": 12.1},
      {"seq": 2, "ttl": 64, "time": 11.8},
      ...
    ]
  }
}
```

**压缩后** (1KB):
```json
{
  "ping": {
    "status": "ok",
    "loss": 0.0,
    "rtt": 12.3
  }
}
```

### 策略2: 状态编码

使用简短的状态码替代详细描述:

**压缩前**:
```json
{
  "dns_resolution": {
    "status": "success",
    "message": "域名解析成功"
  },
  "network_connectivity": {
    "status": "reachable",
    "message": "网络连通正常"
  }
}
```

**压缩后**:
```json
{
  "dns": "✓",
  "ping": "✓",
  "http": "✗"
}
```

### 策略3: 滑动窗口

只保留最近N步的详细信息:

```
策略说明:
- 保留最近3步的完整结果
- 更早的步骤只保留状态摘要
- 最初的问题描述始终保留

示例:
步骤1-5: 只保留"已完成"状态
步骤6: 保留摘要信息
步骤7-8: 保留详细信息
步骤9(当前): 完整上下文
```

## 参数传递规则

### 规则1: 直接传递

后续步骤直接使用前序步骤的输出:

```
DNS primary_ip → Ping target
Ping target → HTTP url (需要格式转换)
```

**上下文更新**:
```json
{
  "step_results": {
    "dns_resolve": {
      "primary_ip": "192.168.1.100"  // 保留
    }
  },
  "next_action": {
    "parameters": {
      "target": "192.168.1.100"  // 直接使用
    }
  }
}
```

### 规则2: 格式转换传递

需要进行格式转换后传递:

```
Ping target (IP) → HTTP url (需要添加协议)
示例: "192.168.1.100" → "http://192.168.1.100"
```

**上下文更新**:
```json
{
  "step_results": {
    "ping_test": {
      "target": "192.168.1.100"  // 保留原值
    }
  },
  "next_action": {
    "parameters": {
      "url": "http://192.168.1.100"  // 转换后的值
    }
  },
  "transformations": {
    "ip_to_url": {
      "source": "192.168.1.100",
      "result": "http://192.168.1.100"
    }
  }
}
```

### 规则3: 条件传递

根据条件决定是否传递:

```
如果connectivity_status = "reachable":
  传递target到HTTP检查
否则:
  不传递,跳转到设备检查分支
```

**上下文更新**:
```json
{
  "step_results": {
    "ping_test": {
      "connectivity_status": "reachable",  // 条件字段
      "target": "192.168.1.100"
    }
  },
  "decision": {
    "condition": "connectivity_status == reachable",
    "matched": true,
    "action": "continue_to_http_check"
  },
  "next_action": {
    "action_type": "http_check",
    "parameters": {
      "url": "http://192.168.1.100"  // 条件满足,传递参数
    }
  }
}
```

## 上下文持久化策略

### 短期存储(会话期间)

在诊断会话进行期间,完整保留上下文:

```
存储位置: 内存或会话缓存
保留时长: 会话结束前
数据量: 无限制
用途: 支持诊断流程的连续性
```

### 中期存储(会话完成后)

会话完成后,压缩保存关键信息:

```
存储位置: 数据库
保留时长: 30天
数据量: 压缩版本(仅关键信息)
用途: 历史查询和问题追踪
```

### 长期存储(归档)

重要诊断案例的永久保存:

```
存储位置: 归档数据库
保留时长: 永久
数据量: 进一步压缩(仅摘要)
用途: 统计分析和知识积累
```

## 上下文大小限制

### 限制规则

```
软限制(建议): 10KB
  - 超过时触发压缩
  - 使用摘要提取策略

硬限制(强制): 50KB
  - 超过时强制压缩
  - 使用滑动窗口策略
  - 删除最早的步骤详情

紧急限制: 100KB
  - 超过时终止上下文扩展
  - 只保留当前步骤和下一步参数
  - 发出警告通知
```

### 压缩触发条件

```python
if context_size > 10KB:
    apply_summary_extraction()
    
if context_size > 50KB:
    apply_sliding_window(window_size=3)
    
if context_size > 100KB:
    keep_only_essential_info()
    log_warning("Context size exceeded limit")
```

## Ollama上下文管理提示词

### 信息提取提示

```
当你收到API响应时,请按以下步骤提取信息:

1. 识别响应类型(成功/失败)
2. 提取核心业务字段:
   - 状态标识(status, success, error)
   - 关键结果(ip, status_code, connectivity)
   - 性能指标(response_time, rtt)
3. 忽略以下字段:
   - ID和时间戳(query_id, timestamp)
   - 技术细节(server_used, cache_hit)
   - 调试信息(stack_trace, detailed_logs)
4. 将提取的信息以JSON格式添加到上下文
```

### 上下文压缩提示

```
当上下文大小超过10KB时,执行压缩:

1. 检查每个步骤的结果
2. 只保留以下信息:
   - 步骤名称和状态(成功/失败)
   - 关键参数(target, ip, domain)
   - 决策依据(status_code, connectivity_status)
3. 删除以下信息:
   - 详细的响应数据
   - 性能统计详情
   - 历史步骤的完整结果(保留摘要)
4. 使用状态编码(✓/✗)替代长文本描述
```

### 参数传递提示

```
在生成下一步API调用时:

1. 从上下文中查找所需参数的来源
2. 检查参数是否需要格式转换
3. 验证参数值的有效性
4. 将参数来源记录在上下文中
5. 更新next_action字段
```

## 实际示例

### 示例1: 完整诊断流程的上下文演变

**初始状态**:
```json
{
  "problem": "网站www.example.com无法访问",
  "current_step": "dns_resolve"
}
```

**DNS解析后**:
```json
{
  "problem": "网站www.example.com无法访问",
  "current_step": "ping_test",
  "target_info": {
    "domain": "www.example.com",
    "ip": "192.168.1.100"
  },
  "step_results": {
    "dns_resolve": {
      "status": "success",
      "primary_ip": "192.168.1.100"
    }
  }
}
```

**Ping测试后**:
```json
{
  "problem": "网站www.example.com无法访问",
  "current_step": "http_check",
  "target_info": {
    "domain": "www.example.com",
    "ip": "192.168.1.100"
  },
  "step_results": {
    "dns_resolve": {"status": "✓"},  // 压缩
    "ping_test": {
      "status": "success",
      "connectivity": "reachable",
      "rtt": 12.3
    }
  }
}
```

**HTTP检查后(完成)**:
```json
{
  "problem": "网站www.example.com无法访问",
  "diagnosis_complete": true,
  "target_info": {
    "domain": "www.example.com",
    "ip": "192.168.1.100"
  },
  "state": {
    "dns": "✓",
    "ping": "✓",
    "http": "✓"
  },
  "conclusion": "网站可以正常访问,所有检查通过"
}
```

## 注意事项

1. **性能优先**: 上下文压缩应该高效,避免复杂的处理逻辑
2. **一致性**: 使用统一的字段命名和结构
3. **可追溯**: 保留参数来源信息,便于问题追踪
4. **用户友好**: 压缩时保留用户关心的信息
5. **安全性**: 脱敏敏感信息(IP、域名等)
6. **版本兼容**: 上下文结构变更时保持向后兼容
