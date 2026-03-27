# 网管系统接口文档示例

# 网管系统接口文档

## 快速索引 - API方法对照表

| HTTP方法 | 接口路径 | 功能描述 | 主要场景 |
|------------|------------|----------|----------|
| **GET** | `/devices/{device_id}/ports` | 获取设备端口列表 | 端口状态查询 |
| **GET** | `/devices/{device_id}/ports/{port_id}` | 获取单个端口详情 | 单端口故障诊断 |
| **PUT** | `/devices/{device_id}/ports/{port_id}/config` | 配置端口参数 | 端口设置修改 |
| **POST** | `/dns/resolve` | DNS域名解析 | 网站访问问题诊断 |
| **POST** | `/dns/reverse` | DNS反向查询 | IP地址反查 |
| **POST** | `/connectivity/ping` | PING连通性测试 | 网络连通性检测 |
| **POST** | `/connectivity/traceroute` | 路由跟踪测试 | 网络路径分析 |
| **POST** | `/connectivity/port-scan` | 端口扫描测试 | 服务端口检测 |
| **POST** | `/connectivity/http-check` | HTTP服务检测 | Web服务诊断 |
| **GET** | `/ip-management/subnets` | 获取子网信息 | 子网管理 |
| **GET** | `/ip-management/ip-address/{ip}` | 查询IP地址信息 | IP地址管理 |
| **POST** | `/ip-management/ip-address/assign` | 分配IP地址 | IP地址分配 |
| **DELETE** | `/ip-management/ip-address/{ip}` | 释放IP地址 | IP地址释放 |
| **GET** | `/devices` | 获取设备列表 | 设备管理 |
| **GET** | `/devices/{device_id}/status` | 获取设备状态 | 设备状态检查 |

> ❗ **重要提示**: 所有测试类操作（DNS解析、PING、端口扫描等）都使用 **POST** 方法，查询类操作使用 **GET** 方法。

---

## 概述

本文档提供了网管系统的核心REST API接口规范，主要包含端口状态管理、连通性测试、IP地址管理等功能。这些接口支持智能运维系统的自动化故障诊断和处置。

**基础信息**
- 基础URL: `http://localhost:8080/api/v1` （模拟环境）
- 生产URL: `https://netmanager.example.com/api/v1`
- 认证方式: Bearer Token
- 内容类型: `application/json`
- 字符编码: `UTF-8`

---

## 1. 设备端口状态管理

### 获取设备端口列表 - GET `/devices/{device_id}/ports`

**HTTP方法**: GET  
**接口路径**: `/devices/{device_id}/ports`  
**功能描述**: 获取设备的所有端口状态信息。
**使用场景**: 网络设备故障诊断、端口状态检查

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| device_id | string | 是 | 设备唯一标识符 |

**查询参数**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| port_type | string | 否 | all | 端口类型：ethernet, fiber, wireless, all |
| status | string | 否 | all | 端口状态：up, down, testing, all |
| limit | integer | 否 | 50 | 返回数量限制 |
| offset | integer | 否 | 0 | 分页偏移量 |

**请求示例**
```bash
GET /devices/SW-001/ports?port_type=ethernet&status=down
Authorization: Bearer your_token_here
```

**响应示例**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "device_id": "SW-001",
    "total_ports": 48,
    "ports": [
      {
        "port_id": "Gi0/1",
        "port_name": "GigabitEthernet0/1",
        "port_type": "ethernet",
        "status": "up",
        "admin_status": "up",
        "speed": "1000Mbps",
        "duplex": "full",
        "vlan_id": 100,
        "mac_address": "00:1a:2b:3c:4d:5e",
        "last_change": "2024-01-15T10:30:00Z",
        "description": "服务器连接端口",
        "statistics": {
          "bytes_in": 1024000000,
          "bytes_out": 512000000,
          "packets_in": 1000000,
          "packets_out": 500000,
          "errors_in": 0,
          "errors_out": 0
        }
      }
    ],
    "timestamp": "2024-01-15T14:30:00Z"
  }
}
```

### 获取单个端口详情 - GET `/devices/{device_id}/ports/{port_id}`

**HTTP方法**: GET  
**接口路径**: `/devices/{device_id}/ports/{port_id}`  
**功能描述**: 获取指定端口的详细状态信息。
**使用场景**: 单个端口故障诊断

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| device_id | string | 是 | 设备唯一标识符 |
| port_id | string | 是 | 端口标识符，如 Gi0/1 |

**响应状态码**
- 200: 成功获取端口信息
- 404: 设备或端口不存在
- 403: 权限不足

### 配置端口参数 - PUT `/devices/{device_id}/ports/{port_id}/config`

**HTTP方法**: PUT  
**接口路径**: `/devices/{device_id}/ports/{port_id}/config`  
**功能描述**: 配置端口参数。
**使用场景**: 端口参数修改、端口修复

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| device_id | string | 是 | 设备唯一标识符 |
| port_id | string | 是 | 端口标识符 |

**请求体**
```json
{
  "admin_status": "up",
  "speed": "auto",
  "duplex": "auto",
  "vlan_id": 200,
  "description": "更新后的端口描述"
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Port configuration updated successfully",
  "data": {
    "port_id": "Gi0/1",
    "config_applied": true,
    "timestamp": "2024-01-15T14:35:00Z"
  }
}
```

---

## 2. DNS解析服务

### DNS域名解析 - POST `/dns/resolve`

**HTTP方法**: POST  
**接口路径**: `/dns/resolve`  
**功能描述**: 解析域名对应的IP地址，支持A记录、AAAA记录等类型查询。
**使用场景**: 网站访问问题、域名解析失败、DNS相关故障诊断

**请求体**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| domain | string | 是 | - | 要解析的域名 |
| record_type | string | 否 | A | DNS记录类型：A, AAAA, CNAME, MX, TXT |
| dns_server | string | 否 | auto | 指定DNS服务器，auto表示使用系统默认 |
| timeout | integer | 否 | 5 | 查询超时时间（秒） |

**请求示例**
```json
{
  "domain": "www.example.com",
  "record_type": "A",
  "dns_server": "8.8.8.8",
  "timeout": 5
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "DNS resolution completed",
  "data": {
    "query_id": "dns_20240115_140000_001",
    "domain": "www.example.com",
    "record_type": "A",
    "status": "success",
    "records": [
      {
        "type": "A",
        "value": "93.184.216.34",
        "ttl": 3600,
        "priority": null
      },
      {
        "type": "A", 
        "value": "93.184.216.35",
        "ttl": 3600,
        "priority": null
      }
    ],
    "resolved_ips": ["93.184.216.34", "93.184.216.35"],
    "primary_ip": "93.184.216.34",
    "dns_server_used": "8.8.8.8",
    "query_time": "2024-01-15T14:00:00Z",
    "response_time_ms": 45
  }
}
```

**返回字段说明**
- `records`: DNS解析记录数组
- `resolved_ips`: 解析得到的所有IP地址（用于后续自动化步骤）
- `primary_ip`: 主要IP地址（通常为第一个，用于后续ping测试等）
- `dns_server_used`: 实际使用的DNS服务器
- `response_time_ms`: DNS查询响应时间

### DNS反向查询 - POST `/dns/reverse`

**HTTP方法**: POST  
**接口路径**: `/dns/reverse`  
**功能描述**: 执行反向DNS查询，根据IP地址查询对应的域名。
**使用场景**: IP地址反查、设备识别

**请求体**
```json
{
  "ip_address": "93.184.216.34",
  "timeout": 5
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Reverse DNS lookup completed",
  "data": {
    "query_id": "rdns_20240115_140100_002",
    "ip_address": "93.184.216.34",
    "status": "success",
    "hostnames": ["www.example.com", "example.com"],
    "primary_hostname": "www.example.com",
    "query_time": "2024-01-15T14:01:00Z",
    "response_time_ms": 32
  }
}
```

---

## 3. 连通性测试

### PING连通性测试 - POST `/connectivity/ping`

**HTTP方法**: POST  
**接口路径**: `/connectivity/ping`  
**功能描述**: 执行PING连通性测试。
**使用场景**: 网络连通性问题、服务器不可达、网络延迟检测

**请求体**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| target | string | 是 | - | 目标IP地址或主机名 |
| source | string | 否 | auto | 源IP地址 |
| count | integer | 否 | 5 | PING包数量 |
| timeout | integer | 否 | 3 | 超时时间（秒） |
| packet_size | integer | 否 | 64 | 数据包大小（字节） |

**请求示例**
```json
{
  "target": "192.168.1.100",
  "source": "192.168.1.1",
  "count": 10,
  "timeout": 5
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Ping test completed",
  "data": {
    "test_id": "ping_20240115_143000_001",
    "target": "192.168.1.100",
    "source": "192.168.1.1",
    "packets_sent": 10,
    "packets_received": 8,
    "packet_loss": "20%",
    "packet_loss_rate": 0.2,
    "min_rtt": 1.2,
    "max_rtt": 15.8,
    "avg_rtt": 5.6,
    "std_dev": 4.2,
    "status": "partial_success",
    "connectivity_status": "reachable_with_loss",
    "details": [
      {
        "sequence": 1,
        "rtt": 1.5,
        "status": "success"
      },
      {
        "sequence": 2,
        "rtt": null,
        "status": "timeout"
      }
    ],
    "start_time": "2024-01-15T14:30:00Z",
    "end_time": "2024-01-15T14:30:15Z",
    "next_suggested_actions": [
      {
        "action": "traceroute",
        "reason": "high_packet_loss",
        "parameters": {
          "target": "192.168.1.100"
        }
      },
      {
        "action": "port_scan",
        "reason": "verify_services",
        "parameters": {
          "target": "192.168.1.100",
          "ports": [80, 443, 22]
        }
      }
    ]
  }
}
```

**返回字段说明**
- `packet_loss_rate`: 丢包率的数值形式（0.0-1.0，用于自动化判断）
- `connectivity_status`: 连通性状态枚举值
  - `fully_reachable`: 完全可达（丢包率≤5%）
  - `reachable_with_loss`: 可达但有丢包（5% < 丢包率 ≤ 50%）
  - `barely_reachable`: 勉强可达（50% < 丢包率 < 100%）
  - `unreachable`: 完全不可达（丢包率=100%）
- `next_suggested_actions`: 基于测试结果的建议后续操作（用于自动化执行链）
- `avg_rtt`: 平均往返时间（用于网络质量评估）

### 路由跟踪测试 - POST `/connectivity/traceroute`

**HTTP方法**: POST  
**接口路径**: `/connectivity/traceroute`  
**功能描述**: 执行路由跟踪测试。
**使用场景**: 网络路径分析、连通问题定位

**请求体**
```json
{
  "target": "8.8.8.8",
  "max_hops": 30,
  "timeout": 3
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Traceroute completed",
  "data": {
    "test_id": "trace_20240115_143100_002",
    "target": "8.8.8.8",
    "hops": [
      {
        "hop": 1,
        "ip": "192.168.1.1",
        "hostname": "gateway.local",
        "rtt": [1.2, 1.1, 1.3],
        "avg_rtt": 1.2,
        "status": "success"
      },
      {
        "hop": 2,
        "ip": "10.0.0.1",
        "hostname": null,
        "rtt": [5.4, 5.2, 5.6],
        "avg_rtt": 5.4,
        "status": "success"
      },
      {
        "hop": 3,
        "ip": null,
        "hostname": null,
        "rtt": [null, null, null],
        "avg_rtt": null,
        "status": "timeout"
      }
    ],
    "total_hops": 12,
    "reached_target": true,
    "bottleneck_hop": {
      "hop_number": 5,
      "ip": "203.123.45.67",
      "avg_rtt": 150.2,
      "reason": "highest_latency"
    },
    "network_path_analysis": {
      "total_latency": 45.6,
      "major_delays": [
        {
          "between_hops": [4, 5],
          "delay_increase": 120.5,
          "possible_cause": "wan_link"
        }
      ]
    },
    "status": "completed",
    "start_time": "2024-01-15T14:31:00Z",
    "end_time": "2024-01-15T14:31:30Z",
    "next_suggested_actions": [
      {
        "action": "ping",
        "reason": "test_bottleneck_hop",
        "parameters": {
          "target": "203.123.45.67",
          "count": 10
        }
      }
    ]
  }
}
```

**返回字段说明**
- `reached_target`: 是否成功到达目标地址（用于自动判断）
- `bottleneck_hop`: 网络瓶颈节点信息（用于定位问题）
- `network_path_analysis`: 网络路径分析结果
- `major_delays`: 主要延迟点列表（用于问题定位）

### 端口扫描测试 - POST `/connectivity/port-scan`

**HTTP方法**: POST  
**接口路径**: `/connectivity/port-scan`  
**功能描述**: 执行端口扫描测试。
**使用场景**: 服务端口检测、应用服务可用性

**请求体**
```json
{
  "target": "192.168.1.100",
  "ports": [22, 80, 443, 3389],
  "scan_type": "tcp",
  "timeout": 3
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Port scan completed",
  "data": {
    "test_id": "portscan_20240115_143200_003",
    "target": "192.168.1.100",
    "scan_type": "tcp",
    "results": [
      {
        "port": 22,
        "status": "open",
        "service": "ssh",
        "response_time": 2.1,
        "banner": "SSH-2.0-OpenSSH_8.2"
      },
      {
        "port": 80,
        "status": "open",
        "service": "http",
        "response_time": 1.5,
        "banner": "HTTP/1.1 200 OK\r\nServer: nginx/1.18.0"
      },
      {
        "port": 443,
        "status": "closed",
        "service": "https",
        "response_time": null,
        "banner": null
      },
      {
        "port": 3389,
        "status": "filtered",
        "service": "rdp",
        "response_time": null,
        "banner": null
      }
    ],
    "summary": {
      "total_ports": 4,
      "open_ports": 2,
      "closed_ports": 1,
      "filtered_ports": 1,
      "open_port_list": [22, 80],
      "service_summary": {
        "ssh": "available",
        "http": "available",
        "https": "unavailable",
        "rdp": "blocked"
      }
    },
    "security_analysis": {
      "risk_level": "medium",
      "open_services": ["ssh", "http"],
      "security_concerns": [
        {
          "service": "http",
          "issue": "unencrypted_traffic",
          "recommendation": "enable_https"
        }
      ]
    },
    "start_time": "2024-01-15T14:32:00Z",
    "end_time": "2024-01-15T14:32:10Z",
    "next_suggested_actions": [
      {
        "action": "http_check",
        "reason": "verify_web_service",
        "parameters": {
          "url": "http://192.168.1.100",
          "method": "GET"
        }
      }
    ]
  }
}
```

**返回字段说明**
- `open_port_list`: 开放端口列表（用于后续自动化步骤）
- `service_summary`: 服务状态摘要（用于快速判断）
- `security_analysis`: 安全分析结果
- `banner`: 服务版本信息（用于漏洞分析）

### HTTP服务检测 - POST `/connectivity/http-check`

**HTTP方法**: POST  
**接口路径**: `/connectivity/http-check`  
**功能描述**: 执行HTTP/HTTPS服务可用性检测。
**使用场景**: Web服务检测、HTTP响应验证

**请求体**
```json
{
  "url": "http://www.example.com",
  "method": "GET",
  "timeout": 10,
  "follow_redirects": true,
  "verify_ssl": true,
  "headers": {
    "User-Agent": "NetworkManager/1.0"
  }
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "HTTP check completed",
  "data": {
    "test_id": "http_20240115_143300_004",
    "url": "http://www.example.com",
    "final_url": "https://www.example.com",
    "method": "GET",
    "status_code": 200,
    "status_text": "OK",
    "response_time": 850,
    "ssl_info": {
      "enabled": true,
      "certificate_valid": true,
      "certificate_expiry": "2024-12-31T23:59:59Z",
      "certificate_issuer": "Let's Encrypt",
      "ssl_version": "TLSv1.3"
    },
    "redirects": [
      {
        "from": "http://www.example.com",
        "to": "https://www.example.com",
        "status_code": 301
      }
    ],
    "response_headers": {
      "content-type": "text/html; charset=UTF-8",
      "server": "nginx/1.18.0",
      "content-length": "1234"
    },
    "performance_metrics": {
      "dns_lookup_time": 45,
      "tcp_connect_time": 120,
      "ssl_handshake_time": 180,
      "server_response_time": 350,
      "content_download_time": 155
    },
    "availability_status": "fully_available",
    "service_health": {
      "status": "healthy",
      "response_time_category": "normal",
      "ssl_security_score": 95
    },
    "start_time": "2024-01-15T14:33:00Z",
    "end_time": "2024-01-15T14:33:01Z",
    "next_suggested_actions": [
      {
        "action": "dns_resolve",
        "reason": "verify_dns_config",
        "parameters": {
          "domain": "www.example.com",
          "record_type": "A"
        }
      }
    ]
  }
}
```

**返回字段说明**
- `availability_status`: 服务可用性状态
  - `fully_available`: 完全可用（200-299状态码）
  - `partially_available`: 部分可用（300-399重定向）
  - `client_error`: 客户端错误（400-499）
  - `server_error`: 服务器错误（500-599）
  - `unreachable`: 无法访问（连接失败）
- `final_url`: 经过重定向后的最终URL
- `performance_metrics`: 性能指标分解（用于性能问题定位）
- `ssl_info`: SSL证书信息（用于安全检查）

---

## 4. IP地址管理

### GET `/ip-management/subnets`

获取所有子网信息。

**查询参数**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| vlan_id | integer | 否 | - | VLAN ID过滤 |
| status | string | 否 | all | 子网状态：active, inactive, all |
| limit | integer | 否 | 20 | 返回数量限制 |

**响应示例**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "subnets": [
      {
        "subnet_id": "subnet_001",
        "network": "192.168.1.0/24",
        "vlan_id": 100,
        "gateway": "192.168.1.1",
        "dns_servers": ["8.8.8.8", "8.8.4.4"],
        "dhcp_range": {
          "start": "192.168.1.100",
          "end": "192.168.1.200"
        },
        "usage": {
          "total_ips": 254,
          "used_ips": 156,
          "available_ips": 98,
          "utilization": 61.4,
          "utilization_level": "normal"
        },
        "status": "active",
        "health_status": "healthy",
        "description": "办公网络",
        "created_at": "2024-01-01T00:00:00Z"
      }
    ],
    "total_count": 15,
    "timestamp": "2024-01-15T14:35:00Z"
  }
}
```

**返回字段说明**
- `utilization_level`: 利用率等级
  - `low`: 低利用率（<30%）
  - `normal`: 正常利用率（30%-80%）
  - `high`: 高利用率（80%-95%）
  - `critical`: 危险利用率（>95%）
- `health_status`: 子网健康状态（用于自动判断）

### GET `/ip-management/ip-address/{ip_address}`

查询IP地址详细信息。

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| ip_address | string | 是 | IP地址，如 192.168.1.100 |

**响应示例**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "ip_address": "192.168.1.100",
    "status": "assigned",
    "assignment_type": "static",
    "availability_status": "in_use",
    "device_info": {
      "hostname": "server-01",
      "mac_address": "00:1a:2b:3c:4d:5e",
      "device_type": "server",
      "manufacturer": "Dell Inc.",
      "last_seen": "2024-01-15T14:30:00Z",
      "online_status": "online"
    },
    "subnet": {
      "network": "192.168.1.0/24",
      "vlan_id": 100,
      "gateway": "192.168.1.1",
      "subnet_name": "办公网络"
    },
    "dns_records": [
      {
        "type": "A",
        "name": "server-01.company.com",
        "ttl": 3600
      },
      {
        "type": "PTR",
        "name": "100.1.168.192.in-addr.arpa",
        "ttl": 3600
      }
    ],
    "lease_info": {
      "assigned_at": "2024-01-10T08:00:00Z",
      "expires_at": null,
      "lease_duration": "permanent",
      "dhcp_server": null
    },
    "connectivity_info": {
      "last_ping_success": "2024-01-15T14:29:00Z",
      "avg_response_time": 1.2,
      "reachable": true
    },
    "usage_history": {
      "first_seen": "2024-01-10T08:00:00Z",
      "assignment_count": 1,
      "previous_assignments": []
    },
    "related_services": [
      {
        "port": 22,
        "service": "ssh",
        "status": "active"
      },
      {
        "port": 80,
        "service": "http",
        "status": "active"
      }
    ]
  }
}
```

**返回字段说明**
- `availability_status`: IP可用性状态
  - `available`: 可用（未分配）
  - `in_use`: 使用中（已分配且在线）
  - `reserved`: 保留（已分配但离线）
  - `conflict`: 冲突（多个设备使用）
- `online_status`: 设备在线状态（用于自动判断）
- `related_services`: 该IP上运行的服务列表（用于后续测试）

### POST `/ip-management/ip-address/assign`

分配IP地址。

**请求体**
```json
{
  "ip_address": "192.168.1.150",
  "mac_address": "00:1a:2b:3c:4d:5f",
  "hostname": "new-device",
  "assignment_type": "static",
  "description": "新增服务器"
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "IP address assigned successfully",
  "data": {
    "ip_address": "192.168.1.150",
    "assignment_id": "assign_20240115_001",
    "status": "assigned",
    "assigned_at": "2024-01-15T14:40:00Z"
  }
}
```

### DELETE `/ip-management/ip-address/{ip_address}`

释放IP地址。

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| ip_address | string | 是 | 要释放的IP地址 |

**响应示例**
```json
{
  "code": 200,
  "message": "IP address released successfully",
  "data": {
    "ip_address": "192.168.1.150",
    "previous_status": "assigned",
    "current_status": "available",
    "released_at": "2024-01-15T14:45:00Z"
  }
}
```

---

## 5. 设备管理

### GET `/devices`

获取设备列表。

**查询参数**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| device_type | string | 否 | all | 设备类型：switch, router, server, all |
| status | string | 否 | all | 设备状态：online, offline, maintenance, all |
| location | string | 否 | - | 位置过滤 |

**响应示例**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "devices": [
      {
        "device_id": "SW-001",
        "device_name": "Core Switch 01",
        "device_type": "switch",
        "model": "Cisco Catalyst 2960",
        "ip_address": "192.168.1.10",
        "mac_address": "00:1a:2b:3c:4d:01",
        "status": "online",
        "location": "机房A-机柜01",
        "firmware_version": "15.2.7",
        "uptime": 15768000,
        "last_seen": "2024-01-15T14:30:00Z",
        "management": {
          "snmp_community": "public",
          "ssh_enabled": true,
          "web_management": true
        }
      }
    ],
    "total_count": 25,
    "timestamp": "2024-01-15T14:50:00Z"
  }
}
```

### GET `/devices/{device_id}/status`

获取设备状态详情。

**响应示例**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "device_id": "SW-001",
    "status": "online",
    "health_score": 95,
    "system_info": {
      "cpu_usage": 25.6,
      "memory_usage": 45.2,
      "temperature": 42.5,
      "fan_status": "normal",
      "power_status": "normal"
    },
    "interfaces": {
      "total": 48,
      "up": 24,
      "down": 20,
      "testing": 4
    },
    "last_reboot": "2024-01-01T02:00:00Z",
    "uptime_seconds": 1296000,
    "alerts": [
      {
        "severity": "warning",
        "message": "Port Gi0/15 excessive errors",
        "timestamp": "2024-01-15T12:00:00Z"
      }
    ]
  }
}
```

---

## 6. SNMP监控

### GET `/snmp/{device_ip}/walk`

执行SNMP Walk操作。

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| device_ip | string | 是 | 设备IP地址 |

**查询参数**
| 参数名 | 类型 | 必需 | 默认值 | 描述 |
|--------|------|------|--------|------|
| oid | string | 是 | - | SNMP OID |
| community | string | 否 | public | SNMP团体名 |
| version | string | 否 | 2c | SNMP版本：1, 2c, 3 |

**请求示例**
```bash
GET /snmp/192.168.1.10/walk?oid=1.3.6.1.2.1.2.2.1.2&community=public
```

**响应示例**
```json
{
  "code": 200,
  "message": "SNMP walk completed",
  "data": {
    "device_ip": "192.168.1.10",
    "oid": "1.3.6.1.2.1.2.2.1.2",
    "results": [
      {
        "oid": "1.3.6.1.2.1.2.2.1.2.1",
        "value": "FastEthernet0/1",
        "type": "STRING"
      },
      {
        "oid": "1.3.6.1.2.1.2.2.1.2.2",
        "value": "FastEthernet0/2",
        "type": "STRING"
      }
    ],
    "total_results": 48,
    "query_time": "2024-01-15T15:00:00Z",
    "response_time": 1.25
  }
}
```

### POST `/snmp/bulk-query`

批量SNMP查询。

**请求体**
```json
{
  "devices": [
    "192.168.1.10",
    "192.168.1.11",
    "192.168.1.12"
  ],
  "oids": [
    "1.3.6.1.2.1.1.3.0",
    "1.3.6.1.2.1.1.5.0"
  ],
  "community": "public",
  "timeout": 5
}
```

**响应示例**
```json
{
  "code": 200,
  "message": "Bulk SNMP query completed",
  "data": {
    "query_id": "bulk_20240115_150500_001",
    "results": [
      {
        "device_ip": "192.168.1.10",
        "status": "success",
        "values": [
          {
            "oid": "1.3.6.1.2.1.1.3.0",
            "value": "124567890",
            "type": "TimeTicks"
          },
          {
            "oid": "1.3.6.1.2.1.1.5.0",
            "value": "Core-Switch-01",
            "type": "STRING"
          }
        ]
      }
    ],
    "summary": {
      "total_devices": 3,
      "successful": 2,
      "failed": 1,
      "execution_time": 2.5
    }
  }
}
```

---

## 7. 错误码说明

| 错误码 | 说明 | 解决方案 |
|--------|------|----------|
| 400 | 请求参数错误 | 检查请求参数格式和必需字段 |
| 401 | 未授权访问 | 检查认证token是否有效 |
| 403 | 权限不足 | 确认用户具有相应操作权限 |
| 404 | 资源不存在 | 确认设备ID、端口ID等是否正确 |
| 408 | 请求超时 | 增加超时时间或检查网络连接 |
| 422 | 参数验证失败 | 检查参数类型和取值范围 |
| 500 | 服务器内部错误 | 联系管理员或稍后重试 |
| 503 | 服务暂不可用 | 设备可能离线或服务维护中 |

---

## 8. 动态参数设置示例

### 场景1：Web网站故障排查流程

以排查 `www.example.com` 为例，展示如何基于前一步结果动态设置后续参数。

**步骤1：DNS解析**
```bash
POST /dns/resolve
{
  "domain": "www.example.com",
  "record_type": "A"
}

# 返回结果
{
  "data": {
    "resolved_ips": ["93.184.216.34", "93.184.216.35"],
    "primary_ip": "93.184.216.34"
  }
}
```

**步骤2：基于解析结果执行Ping测试**
```bash
# 自动提取 primary_ip 作为 target 参数
POST /connectivity/ping
{
  "target": "${previous_result.data.primary_ip}",  # 动态参数
  "count": 5
}

# 返回结果
{
  "data": {
    "connectivity_status": "unreachable",
    "packet_loss_rate": 1.0,
    "next_suggested_actions": [
      {
        "action": "traceroute",
        "parameters": {
          "target": "93.184.216.34"
        }
      }
    ]
  }
}
```

**步骤3：基于Ping结果执行路由跟踪**
```bash
# 如果ping失败，自动触发traceroute
POST /connectivity/traceroute
{
  "target": "${previous_result.data.target}",  # 继承上一步目标
  "max_hops": 30
}

# 返回结果
{
  "data": {
    "reached_target": false,
    "bottleneck_hop": {
      "hop_number": 3,
      "ip": "192.168.1.1"
    }
  }
}
```

**步骤4：检查网关设备状态**
```bash
# 基于瓶颈节点IP查询设备状态
GET /ip-management/ip-address/${previous_result.data.bottleneck_hop.ip}

# 返回结果
{
  "data": {
    "device_info": {
      "hostname": "gateway-01",
      "device_type": "router",
      "online_status": "offline"
    }
  }
}
```

### 场景2：端口服务故障排查

**步骤1：端口扫描**
```bash
POST /connectivity/port-scan
{
  "target": "192.168.1.100",
  "ports": [80, 443, 22, 3389]
}

# 返回结果
{
  "data": {
    "summary": {
      "open_port_list": [22, 80]
    }
  }
}
```

**步骤2：检测开放的Web服务**
```bash
# 基于开放端口自动检测HTTP服务
POST /connectivity/http-check
{
  "url": "http://${target_ip}:${open_port}",  # 动态构造URL
  "method": "GET"
}

# 实际请求
POST /connectivity/http-check
{
  "url": "http://192.168.1.100:80",
  "method": "GET"
}
```

### 参数动态设置规则

**1. 参数引用语法**
```javascript
// 引用前一步结果的字段
"${previous_result.data.field_name}"

// 引用多层嵌套字段
"${previous_result.data.device_info.ip_address}"

// 引用数组元素
"${previous_result.data.resolved_ips[0]}"
```

**2. 条件判断逻辑**
```javascript
// 基于状态的条件执行
if (previous_result.data.connectivity_status === "unreachable") {
  next_action = "traceroute";
} else if (previous_result.data.packet_loss_rate > 0.1) {
  next_action = "detailed_ping";
}

// 基于数值阈值的判断
if (previous_result.data.avg_rtt > 100) {
  next_action = "network_performance_analysis";
}
```

**3. 数组处理逻辑**
```javascript
// 遍历所有解析的IP
for (ip of previous_result.data.resolved_ips) {
  ping_test(ip);
}

// 遍历所有开放端口
for (port of previous_result.data.summary.open_port_list) {
  if (port === 80 || port === 443) {
    http_check(target_ip, port);
  }
}
```

---

## 9. SDK 示例

### Python SDK 示例

```python
import requests
from typing import Dict, List, Optional

class NetworkManagerAPI:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip('/')
        self.headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def get_device_ports(self, device_id: str, port_type: str = 'all') -> Dict:
        """获取设备端口状态"""
        url = f"{self.base_url}/devices/{device_id}/ports"
        params = {'port_type': port_type}
        
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()
    
    def ping_test(self, target: str, count: int = 5) -> Dict:
        """执行ping测试"""
        url = f"{self.base_url}/connectivity/ping"
        data = {
            'target': target,
            'count': count
        }
        
        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        return response.json()
    
    def get_ip_info(self, ip_address: str) -> Dict:
        """获取IP地址信息"""
        url = f"{self.base_url}/ip-management/ip-address/{ip_address}"
        
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

# 使用示例
api = NetworkManagerAPI(
    base_url="https://netmanager.example.com/api/v1",
    token="your_access_token"
)

# 获取设备端口状态
ports = api.get_device_ports("SW-001", "ethernet")
print(f"Device has {len(ports['data']['ports'])} ports")

# 执行ping测试
ping_result = api.ping_test("192.168.1.100", count=10)
print(f"Ping success rate: {100 - float(ping_result['data']['packet_loss'].rstrip('%')):.1f}%")
```

---

## 10. 使用场景示例

### 场景1：Web网站无法访问的级联诊断

**问题描述**：用户反馈无法访问 `www.company.com`

```bash
# 第1步：自动解析域名
POST /dns/resolve
{
  "domain": "www.company.com",
  "record_type": "A"
}
# 返回：primary_ip = "203.123.45.67"

# 第2步：自动ping测试解析的IP
POST /connectivity/ping
{
  "target": "203.123.45.67",  # 从第1步自动获取
  "count": 5
}
# 返回：connectivity_status = "unreachable"

# 第3步：自动执行路由跟踪
POST /connectivity/traceroute
{
  "target": "203.123.45.67"  # 从第2步继承
}
# 返回：bottleneck_hop.ip = "192.168.1.1"

# 第4步：自动检查网关设备状态
GET /ip-management/ip-address/192.168.1.1  # 从第3步自动获取
# 返回：device_info.online_status = "offline"

# 结论：网关设备离线导致外网不可达
```

### 场景2：端口服务故障的级联诊断

**问题描述**：服务器 `192.168.1.100` 上的Web服务无法访问

```bash
# 第1步：自动检查IP基本连通性
POST /connectivity/ping
{
  "target": "192.168.1.100",
  "count": 5
}
# 返回：connectivity_status = "fully_reachable"

# 第2步：自动扫描常用端口
POST /connectivity/port-scan
{
  "target": "192.168.1.100",
  "ports": [22, 80, 443, 3389]
}
# 返回：open_port_list = [22], summary.service_summary.http = "unavailable"

# 第3步：自动检查系统服务状态（基于SSH可用）
POST /devices/192.168.1.100/services/check
{
  "services": ["nginx", "apache2", "httpd"]
}
# 返回：nginx.status = "stopped"

# 结论：Nginx服务停止导致Web不可用
```

这些接口文档为智能运维系统提供了完整的网络管理能力，支持自动化的故障诊断和处置流程。