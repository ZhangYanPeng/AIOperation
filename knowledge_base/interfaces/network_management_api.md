# 网管系统接口文档示例

## 概述

本文档提供了网管系统的核心REST API接口规范，主要包含端口状态管理、连通性测试、IP地址管理等功能。这些接口支持智能运维系统的自动化故障诊断和处置。

**基础信息**
- 基础URL: `https://netmanager.example.com/api/v1`
- 认证方式: Bearer Token
- 内容类型: `application/json`
- 字符编码: `UTF-8`

---

## 1. 端口状态管理

### GET `/devices/{device_id}/ports`

获取设备的所有端口状态信息。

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

### GET `/devices/{device_id}/ports/{port_id}`

获取指定端口的详细状态信息。

**路径参数**
| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| device_id | string | 是 | 设备唯一标识符 |
| port_id | string | 是 | 端口标识符，如 Gi0/1 |

**响应状态码**
- 200: 成功获取端口信息
- 404: 设备或端口不存在
- 403: 权限不足

### PUT `/devices/{device_id}/ports/{port_id}/config`

配置端口参数。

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

## 2. 连通性测试

### POST `/connectivity/ping`

执行PING连通性测试。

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
    "min_rtt": 1.2,
    "max_rtt": 15.8,
    "avg_rtt": 5.6,
    "std_dev": 4.2,
    "status": "partial_success",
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
    "end_time": "2024-01-15T14:30:15Z"
  }
}
```

### POST `/connectivity/traceroute`

执行路由跟踪测试。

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
        "avg_rtt": 1.2
      },
      {
        "hop": 2,
        "ip": "10.0.0.1",
        "hostname": null,
        "rtt": [5.4, 5.2, 5.6],
        "avg_rtt": 5.4
      }
    ],
    "total_hops": 12,
    "status": "completed",
    "start_time": "2024-01-15T14:31:00Z",
    "end_time": "2024-01-15T14:31:30Z"
  }
}
```

### POST `/connectivity/port-scan`

执行端口扫描测试。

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
        "response_time": 2.1
      },
      {
        "port": 80,
        "status": "open",
        "service": "http",
        "response_time": 1.5
      },
      {
        "port": 443,
        "status": "closed",
        "service": "https",
        "response_time": null
      },
      {
        "port": 3389,
        "status": "filtered",
        "service": "rdp",
        "response_time": null
      }
    ],
    "summary": {
      "total_ports": 4,
      "open_ports": 2,
      "closed_ports": 1,
      "filtered_ports": 1
    },
    "start_time": "2024-01-15T14:32:00Z",
    "end_time": "2024-01-15T14:32:10Z"
  }
}
```

---

## 3. IP地址管理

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
          "utilization": 61.4
        },
        "status": "active",
        "description": "办公网络",
        "created_at": "2024-01-01T00:00:00Z"
      }
    ],
    "total_count": 15,
    "timestamp": "2024-01-15T14:35:00Z"
  }
}
```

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
    "device_info": {
      "hostname": "server-01",
      "mac_address": "00:1a:2b:3c:4d:5e",
      "device_type": "server",
      "last_seen": "2024-01-15T14:30:00Z"
    },
    "subnet": {
      "network": "192.168.1.0/24",
      "vlan_id": 100,
      "gateway": "192.168.1.1"
    },
    "dns_records": [
      {
        "type": "A",
        "name": "server-01.company.com",
        "ttl": 3600
      }
    ],
    "lease_info": {
      "assigned_at": "2024-01-10T08:00:00Z",
      "expires_at": null,
      "lease_duration": "permanent"
    }
  }
}
```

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

## 4. 设备管理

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

## 5. SNMP监控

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

## 6. 错误码说明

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

## 7. SDK 示例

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

## 8. 使用场景示例

### 场景1：端口故障诊断

```bash
# 1. 获取设备所有down状态的端口
GET /devices/SW-001/ports?status=down

# 2. 检查特定端口详情
GET /devices/SW-001/ports/Gi0/15

# 3. 尝试重启端口
PUT /devices/SW-001/ports/Gi0/15/config
{
  "admin_status": "down"
}

PUT /devices/SW-001/ports/Gi0/15/config
{
  "admin_status": "up"
}
```

### 场景2：网络连通性问题排查

```bash
# 1. ping测试检查基本连通性
POST /connectivity/ping
{
  "target": "192.168.1.100",
  "count": 10
}

# 2. 如果ping失败，执行路由跟踪
POST /connectivity/traceroute
{
  "target": "192.168.1.100"
}

# 3. 检查中间网关设备状态
GET /devices/GW-001/status
```

### 场景3：IP地址冲突处理

```bash
# 1. 查询冲突的IP地址信息
GET /ip-management/ip-address/192.168.1.50

# 2. 检查该IP所在子网的使用情况
GET /ip-management/subnets?network=192.168.1.0/24

# 3. 释放冲突的IP地址
DELETE /ip-management/ip-address/192.168.1.50

# 4. 重新分配新的IP地址
POST /ip-management/ip-address/assign
{
  "ip_address": "192.168.1.51",
  "mac_address": "00:1a:2b:3c:4d:5f",
  "hostname": "problematic-device"
}
```

这些接口文档为智能运维系统提供了完整的网络管理能力，支持自动化的故障诊断和处置流程。