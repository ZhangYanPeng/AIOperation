"""
模拟网管系统服务 v2.1
用于智能运维系统的接口调用测试
支持级联自动执行和动态参数设置
"""

from fastapi import FastAPI, HTTPException, Query, Path, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional, Union
import uvicorn
import random
import time
from datetime import datetime, timedelta
import json
import asyncio
from enum import Enum

app = FastAPI(
    title="模拟网管系统API v2.1",
    description="支持级联自动执行的智能运维网管接口",
    version="2.1.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据模型和枚举类型
class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"

class ConnectivityStatus(str, Enum):
    FULLY_REACHABLE = "fully_reachable"
    REACHABLE_WITH_LOSS = "reachable_with_loss"
    BARELY_REACHABLE = "barely_reachable"
    UNREACHABLE = "unreachable"

class AvailabilityStatus(str, Enum):
    AVAILABLE = "available"
    IN_USE = "in_use"
    RESERVED = "reserved"
    CONFLICT = "conflict"

class UtilizationLevel(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"

# DNS解析请求模型
class DNSResolveRequest(BaseModel):
    domain: str = Field(..., description="要解析的域名")
    record_type: str = Field("A", description="DNS记录类型")
    dns_server: str = Field("auto", description="DNS服务器")
    timeout: int = Field(5, description="超时时间")

# 连通性测试请求模型
class PingRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    source: Optional[str] = Field("auto", description="源IP地址")
    count: int = Field(5, description="ping包数量")
    timeout: int = Field(3, description="超时时间")
    packet_size: int = Field(64, description="数据包大小")

class TracerouteRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    max_hops: int = Field(30, description="最大跳数")
    timeout: int = Field(3, description="超时时间")

class PortScanRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    ports: List[int] = Field(..., description="要扫描的端口列表")
    scan_type: str = Field("tcp", description="扫描类型")
    timeout: int = Field(3, description="超时时间")

class HTTPCheckRequest(BaseModel):
    url: str = Field(..., description="要检查的URL")
    method: str = Field("GET", description="HTTP方法")
    timeout: int = Field(10, description="超时时间")
    follow_redirects: bool = Field(True, description="是否跟随重定向")
    verify_ssl: bool = Field(True, description="是否验证SSL")
    headers: Optional[Dict[str, str]] = Field(None, description="请求头")

# IP地址分配请求模型
class IPAssignRequest(BaseModel):
    ip_address: str = Field(..., description="要分配的IP地址")
    mac_address: str = Field(..., description="MAC地址")
    hostname: str = Field(..., description="主机名")
    assignment_type: str = Field("static", description="分配类型")
    description: Optional[str] = Field(None, description="描述")

# SNMP查询请求模型
class SNMPBulkQueryRequest(BaseModel):
    devices: List[str] = Field(..., description="设备IP列表")
    oids: List[str] = Field(..., description="OID列表")
    community: str = Field("public", description="SNMP团体名")
    timeout: int = Field(5, description="超时时间")

# 端口配置请求模型
class PortConfigRequest(BaseModel):
    admin_status: Optional[str] = Field(None, description="管理状态")
    speed: Optional[str] = Field(None, description="端口速度")
    duplex: Optional[str] = Field(None, description="双工模式")
    vlan_id: Optional[int] = Field(None, description="VLAN ID")
    description: Optional[str] = Field(None, description="端口描述")

# 响应模型
class DeviceInfo(BaseModel):
    ip: str = Field(..., description="设备IP地址")
    hostname: str = Field(..., description="设备主机名")
    device_type: str = Field(..., description="设备类型")
    status: str = Field(..., description="设备状态")
    uptime: str = Field(..., description="运行时间")

class PortInfo(BaseModel):
    port_number: int = Field(..., description="端口号")
    port_name: str = Field(..., description="端口名称")
    status: str = Field(..., description="端口状态")
    speed: str = Field(..., description="端口速度")
    duplex: str = Field(..., description="双工模式")
    vlan: int = Field(..., description="VLAN ID")

class NetworkTopology(BaseModel):
    devices: List[DeviceInfo]
    connections: List[Dict[str, Any]]

class ConnectivityTest(BaseModel):
    source_ip: str
    target_ip: str
    test_type: str
    packet_count: int = 4

# 模拟数据
MOCK_DEVICES = [
    {
        "ip": "192.168.1.1",
        "hostname": "gateway-router",
        "device_type": "router",
        "status": "online",
        "uptime": "30天 15小时 23分钟",
        "cpu_usage": 15.2,
        "memory_usage": 42.1,
        "interfaces": [
            {"name": "GigabitEthernet0/0", "status": "up", "ip": "192.168.1.1"},
            {"name": "GigabitEthernet0/1", "status": "up", "ip": "10.0.0.1"}
        ]
    },
    {
        "ip": "192.168.1.2",
        "hostname": "core-switch",
        "device_type": "switch",
        "status": "online",
        "uptime": "25天 8小时 45分钟",
        "cpu_usage": 8.7,
        "memory_usage": 35.6,
        "port_count": 24,
        "active_ports": 18
    },
    {
        "ip": "192.168.1.10",
        "hostname": "file-server",
        "device_type": "server",
        "status": "online",
        "uptime": "15天 12小时 30分钟",
        "cpu_usage": 65.3,
        "memory_usage": 78.9,
        "disk_usage": 82.4
    }
]

MOCK_PORTS = [
    {"port_number": i, "port_name": f"FastEthernet{i//8}/{i%8}", 
     "status": random.choice(["up", "down", "admin-down"]),
     "speed": random.choice(["100Mbps", "1Gbps", "10Gbps"]),
     "duplex": random.choice(["full", "half"]),
     "vlan": random.randint(1, 100)}
    for i in range(1, 25)
]

# 智能数据生成辅助函数
def generate_smart_response(operation_type: str, params: dict) -> dict:
    """基于操作类型和参数智能生成响应数据"""
    
    # DNS解析智能响应
    if operation_type == "dns_resolve":
        domain = params.get("domain", "example.com")
        if "fail" in domain.lower():
            return {"code": 500, "message": "DNS resolution failed", "data": None}
        
        # 生成基于域名的一致性IP
        ip_suffix = hash(domain) % 200 + 50
        primary_ip = f"93.184.216.{ip_suffix}"
        
        return {
            "code": 200,
            "message": "DNS resolution completed",
            "data": {
                "domain": domain,
                "primary_ip": primary_ip,
                "resolved_ips": [primary_ip, f"93.184.216.{ip_suffix + 1}"],
                "response_time_ms": random.randint(20, 100)
            }
        }
    
    # 连通性测试智能响应
    elif operation_type == "connectivity_test":
        target = params.get("target", "192.168.1.1")
        
        # 特殊IP模拟不同网络状况
        if target.endswith(".100"):
            # 完全不通
            status = "unreachable"
            loss_rate = 1.0
        elif target.endswith(".200"):
            # 连通性差
            status = "barely_reachable"
            loss_rate = 0.8
        elif "fail" in target:
            status = "unreachable"
            loss_rate = 1.0
        else:
            # 正常连通
            status = "fully_reachable"
            loss_rate = random.uniform(0.0, 0.05)
        
        return {
            "code": 200,
            "message": "Ping test completed",
            "data": {
                "target": target,
                "connectivity_status": status,
                "packet_loss_rate": loss_rate,
                "avg_rtt": random.uniform(10, 50) if loss_rate < 0.5 else None
            }
        }
    
    # 设备状态智能响应
    elif operation_type == "device_status":
        device_id = params.get("device_id", "SW-001")
        
        if "fail" in device_id.lower():
            health_score = random.randint(20, 50)
            cpu_usage = random.uniform(80, 95)
        else:
            health_score = random.randint(70, 95)
            cpu_usage = random.uniform(10, 60)
        
        return {
            "code": 200,
            "message": "Device status retrieved",
            "data": {
                "device_id": device_id,
                "health_score": health_score,
                "cpu_usage": cpu_usage,
                "memory_usage": random.uniform(30, 80)
            }
        }
    
    return {"code": 200, "message": "success", "data": {}}


@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "service": "模拟网管系统 v2.1 - 增强版",
        "version": "2.1.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "supported_apis": [
            "/api/v1/dns/resolve - DNS解析服务",
            "/api/v1/connectivity/ping - 连通性测试",
            "/api/v1/connectivity/http-check - HTTP服务检查",
            "/api/v1/connectivity/port-scan - 端口扫描",
            "/api/v1/devices/{id}/status - 设备状态查询",
            "/api/v1/devices/{id}/ports - 端口状态查询",
            "/api/v1/ip-management/* - IP地址管理"
        ]
    }


# 新增DNS解析接口
@app.post("/api/v1/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    """DNS域名解析服务"""
    return generate_smart_response("dns_resolve", request.dict())


# 新增连通性测试接口
@app.post("/api/v1/connectivity/ping")
async def connectivity_ping(request: PingRequest):
    """网络连通性测试"""
    return generate_smart_response("connectivity_test", request.dict())


# 新增HTTP服务检查接口
@app.post("/api/v1/connectivity/http-check")
async def http_check(request: HTTPCheckRequest):
    """HTTP服务可用性检查"""
    url = request.url
    
    # 模拟不同HTTP响应状况
    if "error" in url.lower() or "fail" in url.lower():
        return {
            "code": 200,
            "message": "HTTP check completed",
            "data": {
                "url": url,
                "status_code": 500,
                "availability_status": "unavailable",
                "response_time_ms": random.randint(5000, 10000),
                "error": "Internal Server Error"
            }
        }
    elif "slow" in url.lower():
        return {
            "code": 200,
            "message": "HTTP check completed",
            "data": {
                "url": url,
                "status_code": 200,
                "availability_status": "degraded",
                "response_time_ms": random.randint(8000, 15000)
            }
        }
    else:
        return {
            "code": 200,
            "message": "HTTP check completed",
            "data": {
                "url": url,
                "status_code": 200,
                "availability_status": "available",
                "response_time_ms": random.randint(200, 1000)
            }
        }


# 新增端口扫描接口
@app.post("/api/v1/connectivity/port-scan")
async def port_scan(request: PortScanRequest):
    """端口扫描服务"""
    target = request.target
    ports = request.ports if hasattr(request, 'ports') and request.ports else [80, 443, 22, 23, 21]
    
    # 模拟端口开放情况
    open_ports = []
    service_map = {80: "HTTP", 443: "HTTPS", 22: "SSH", 23: "Telnet", 21: "FTP"}
    
    for port in ports:
        # 80%概率开放常用端口
        if port in [80, 443, 22] and random.random() < 0.8:
            open_ports.append({
                "port": port,
                "status": "open",
                "service": service_map.get(port, "unknown")
            })
        elif random.random() < 0.3:
            open_ports.append({
                "port": port,
                "status": "open",
                "service": service_map.get(port, "unknown")
            })
    
    return {
        "code": 200,
        "message": "Port scan completed",
        "data": {
            "target": target,
            "open_port_list": [p["port"] for p in open_ports],
            "service_summary": ", ".join([f"{p['service']}({p['port']})" for p in open_ports]),
            "scan_time_ms": random.randint(500, 2000)
        }
    }


# 新增设备状态查询接口
@app.get("/api/v1/devices/{device_id}/status")
async def get_device_status(device_id: str):
    """获取设备状态信息"""
    return generate_smart_response("device_status", {"device_id": device_id})


# 新增设备端口状态查询接口
@app.get("/api/v1/devices/{device_id}/ports")
async def get_device_ports(device_id: str, status: str = Query("all", description="端口状态过滤")):
    """获取设备端口状态"""
    
    # 生成端口数据
    total_ports = random.randint(24, 48)
    ports = []
    problem_ports = []
    
    for i in range(1, total_ports + 1):
        port_id = f"Gi0/{i}"
        
        # 模拟端口故障（15号端口特别容易出问题）
        if i == 15 or ("fail" in device_id.lower() and random.random() < 0.3):
            port_status = "down"
            errors_in = random.randint(100, 1000)
            problem_ports.append(port_id)
        else:
            port_status = "up"
            errors_in = random.randint(0, 10)
        
        ports.append({
            "port_id": port_id,
            "port_name": f"GigabitEthernet0/{i}",
            "status": port_status,
            "admin_status": "up",
            "statistics": {
                "errors_in": errors_in,
                "errors_out": random.randint(0, 5)
            }
        })
    
    # 根据状态过滤
    if status != "all":
        ports = [p for p in ports if p["status"] == status]
    
    return {
        "code": 200,
        "message": "Port status retrieved",
        "data": {
            "device_id": device_id,
            "total_ports": total_ports,
            "ports": ports,
            "problem_ports_list": problem_ports,
            "error_threshold_exceeded": len(problem_ports) > 0
        }
    }


# 新增IP地址管理接口
@app.get("/api/v1/ip-management/subnets")
async def get_subnets():
    """获取子网配置信息"""
    return {
        "code": 200,
        "message": "Subnet information retrieved",
        "data": {
            "subnets": [
                {
                    "subnet_id": "192.168.1.0/24",
                    "vlan_id": 100,
                    "gateway": "192.168.1.1",
                    "dhcp_range": "192.168.1.100-192.168.1.200",
                    "utilization_level": random.choice(["low", "normal", "high"]),
                    "total_ips": 254,
                    "used_ips": random.randint(50, 200)
                }
            ]
        }
    }


@app.get("/api/v1/ip-management/ip-address/{ip_address}")
async def get_ip_address_info(ip_address: str):
    """获取IP地址详细信息"""
    return {
        "code": 200,
        "message": "IP address information retrieved",
        "data": {
            "ip_address": ip_address,
            "status": random.choice(["available", "in_use", "reserved"]),
            "mac_address": f"00:1a:2b:{random.randint(10,99):02x}:{random.randint(10,99):02x}:{random.randint(10,99):02x}",
            "hostname": f"host-{ip_address.split('.')[-1]}",
            "device_type": random.choice(["server", "workstation", "printer", "switch"]),
            "assigned_at": (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat()
        }
    }


# 新增路由跟踪接口
@app.post("/api/v1/connectivity/traceroute")
async def traceroute(request: TracerouteRequest):
    """路由跟踪服务"""
    target = request.target
    max_hops = min(request.max_hops, 30)
    
    # 生成路由跳数
    hops = []
    for i in range(1, random.randint(3, max_hops)):
        hop_ip = f"192.168.{i}.1"
        hops.append({
            "hop": i,
            "ip": hop_ip,
            "hostname": f"router-{i}.local",
            "rtt": [random.uniform(5, 50) for _ in range(3)]
        })
    
    return {
        "code": 200,
        "message": "Traceroute completed",
        "data": {
            "target": target,
            "hops": hops,
            "total_hops": len(hops),
            "destination_reached": random.choice([True, False])
        }
    },
            "智能数据生成",
            "故障场景模拟"
        ],
        "endpoints": [
            "/api/v1/dns/resolve",
            "/api/v1/connectivity/ping",
            "/api/v1/connectivity/traceroute",
            "/api/v1/connectivity/port-scan",
            "/api/v1/connectivity/http-check",
            "/api/v1/devices",
            "/api/v1/devices/{device_id}/ports",
            "/api/v1/ip-management/subnets",
            "/api/v1/ip-management/ip-address/{ip_address}",
            "/api/v1/snmp/bulk-query"
        ]
    }

# =============================================================================
# DNS解析服务
# =============================================================================

@app.post("/api/v1/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    """解析域名对应的IP地址"""
    await asyncio.sleep(random.uniform(0.1, 0.5))  # 模拟DNS查询时间
    
    # 模拟不同DNS服务器的解析结果
    mock_domains = {
        "www.example.com": {
            "8.8.8.8": ["93.184.216.34", "93.184.216.35"],
            "1.1.1.1": ["198.51.100.10", "198.51.100.11"]
        },
        "www.company.com": {
            "8.8.8.8": ["203.123.45.67", "203.123.45.68"],
            "1.1.1.1": ["198.51.100.10", "198.51.100.11"]
        },
        "baidu.com": {
            "8.8.8.8": ["220.181.57.216", "220.181.57.217"],
            "1.1.1.1": ["220.181.57.216", "220.181.57.217"]
        }
    }
    
    domain = request.domain.lower()
    dns_server = request.dns_server if request.dns_server != "auto" else "8.8.8.8"
    
    if domain in mock_domains and dns_server in mock_domains[domain]:
        resolved_ips = mock_domains[domain][dns_server]
    elif domain in mock_domains:
        # 使用默认DNS服务器的结果
        resolved_ips = list(mock_domains[domain].values())[0]
    else:
        # 随机生成IP地址
        resolved_ips = [f"192.168.1.{random.randint(100, 200)}", f"192.168.1.{random.randint(100, 200)}"]
    
    return {
        "code": 200,
        "message": "DNS resolution completed",
        "data": {
            "query_id": f"dns_{int(time.time())}_{random.randint(1000, 9999)}",
            "domain": request.domain,
            "record_type": request.record_type,
            "status": "success",
            "records": [
                {
                    "type": request.record_type,
                    "value": ip,
                    "ttl": random.randint(300, 3600),
                    "priority": None
                }
                for ip in resolved_ips
            ],
            "resolved_ips": resolved_ips,  # 用于后续自动化步骤
            "primary_ip": resolved_ips[0],  # 主要IP地址（用于后续ping测试）
            "dns_server_used": dns_server,
            "query_time": datetime.now().isoformat(),
            "response_time_ms": random.randint(20, 100)
        }
    }

@app.post("/api/v1/dns/reverse")
async def dns_reverse(ip_address: str = Body(..., embed=True)):
    """执行反向DNS查询"""
    await asyncio.sleep(random.uniform(0.1, 0.3))
    
    # 模拟反向DNS结果
    mock_reverse = {
        "93.184.216.34": ["www.example.com", "example.com"],
        "198.51.100.10": ["www.company.com", "company.com"],
        "220.181.57.216": ["baidu.com", "www.baidu.com"]
    }
    
    hostnames = mock_reverse.get(ip_address, [f"host-{ip_address.replace('.', '-')}.local"])
    
    return {
        "code": 200,
        "message": "Reverse DNS lookup completed",
        "data": {
            "query_id": f"rdns_{int(time.time())}_{random.randint(1000, 9999)}",
            "ip_address": ip_address,
            "status": "success",
            "hostnames": hostnames,
            "primary_hostname": hostnames[0],
            "query_time": datetime.now().isoformat(),
            "response_time_ms": random.randint(15, 50)
        }
    }

# =============================================================================
# 连通性测试服务
# =============================================================================

@app.post("/api/v1/connectivity/ping")
async def connectivity_ping(request: PingRequest):
    """执行PING连通性测试"""
    await asyncio.sleep(random.uniform(0.5, 2.0))  # 模拟ping测试时间
    
    target = request.target
    count = request.count
    
    # 模拟不同网络环境的连通性
    if target.startswith("192.168.1."):
        # 内网地址，通常连通性好
        packet_loss_rate = random.uniform(0, 0.05)
        avg_rtt = random.uniform(1, 5)
    elif target.startswith("203.123.45."):
        # 模拟问题IP，连通性差
        packet_loss_rate = random.uniform(0.8, 1.0)
        avg_rtt = random.uniform(50, 100) if packet_loss_rate < 1.0 else 0
    elif target in ["8.8.8.8", "1.1.1.1", "114.114.114.114"]:
        # 公共DNS服务器
        packet_loss_rate = random.uniform(0, 0.02)
        avg_rtt = random.uniform(15, 30)
    else:
        # 其他地址
        packet_loss_rate = random.uniform(0, 0.3)
        avg_rtt = random.uniform(10, 80)
    
    packets_received = int(count * (1 - packet_loss_rate))
    
    # 确定连通性状态
    if packet_loss_rate == 0:
        connectivity_status = ConnectivityStatus.FULLY_REACHABLE
    elif packet_loss_rate <= 0.05:
        connectivity_status = ConnectivityStatus.FULLY_REACHABLE
    elif packet_loss_rate <= 0.5:
        connectivity_status = ConnectivityStatus.REACHABLE_WITH_LOSS
    elif packet_loss_rate < 1.0:
        connectivity_status = ConnectivityStatus.BARELY_REACHABLE
    else:
        connectivity_status = ConnectivityStatus.UNREACHABLE
    
    # 生成后续建议操作
    next_suggested_actions = []
    if connectivity_status == ConnectivityStatus.UNREACHABLE:
        next_suggested_actions.append({
            "action": "traceroute",
            "reason": "unreachable_target",
            "parameters": {
                "target": target
            }
        })
    elif connectivity_status == ConnectivityStatus.REACHABLE_WITH_LOSS:
        next_suggested_actions.append({
            "action": "traceroute",
            "reason": "high_packet_loss",
            "parameters": {
                "target": target
            }
        })
        next_suggested_actions.append({
            "action": "port_scan",
            "reason": "verify_services",
            "parameters": {
                "target": target,
                "ports": [80, 443, 22]
            }
        })
    
    return {
        "code": 200,
        "message": "Ping test completed",
        "data": {
            "test_id": f"ping_{int(time.time())}_{random.randint(1000, 9999)}",
            "target": target,
            "source": request.source,
            "packets_sent": count,
            "packets_received": packets_received,
            "packet_loss": f"{packet_loss_rate * 100:.1f}%",
            "packet_loss_rate": packet_loss_rate,
            "min_rtt": avg_rtt * 0.8 if packets_received > 0 else None,
            "max_rtt": avg_rtt * 1.5 if packets_received > 0 else None,
            "avg_rtt": avg_rtt if packets_received > 0 else None,
            "std_dev": avg_rtt * 0.2 if packets_received > 0 else None,
            "status": "completed",
            "connectivity_status": connectivity_status.value,
            "details": [
                {
                    "sequence": i + 1,
                    "rtt": avg_rtt * random.uniform(0.8, 1.2) if random.random() > packet_loss_rate else None,
                    "status": "success" if random.random() > packet_loss_rate else "timeout"
                }
                for i in range(count)
            ],
            "start_time": datetime.now().isoformat(),
            "end_time": (datetime.now() + timedelta(seconds=count)).isoformat(),
            "next_suggested_actions": next_suggested_actions
        }
    }

@app.post("/api/v1/connectivity/traceroute")
async def connectivity_traceroute(request: TracerouteRequest):
    """执行路由跟踪测试"""
    await asyncio.sleep(random.uniform(2.0, 5.0))  # 模拟traceroute时间
    
    target = request.target
    max_hops = min(request.max_hops, 15)  # 限制最大跳数
    
    # 模拟路由路径
    common_hops = [
        {"hop": 1, "ip": "192.168.1.1", "hostname": "gateway.local", "avg_rtt": 1.2, "status": "success"},
        {"hop": 2, "ip": "10.0.0.1", "hostname": None, "avg_rtt": 5.4, "status": "success"},
        {"hop": 3, "ip": "172.16.1.1", "hostname": "isp-gateway", "avg_rtt": 15.2, "status": "success"}
    ]
    
    hops = common_hops.copy()
    reached_target = True
    bottleneck_hop = None
    
    # 模拟不同情况
    if target.startswith("203.123.45."):
        # 模拟不可达的目标
        reached_target = False
        bottleneck_hop = {"hop_number": 3, "ip": "172.16.1.1", "reason": "last_reachable_hop"}
        for i in range(4, min(max_hops + 1, 8)):
            hops.append({"hop": i, "ip": None, "hostname": None, "avg_rtt": None, "status": "timeout"})
    else:
        # 模拟正常路由
        for i in range(4, min(max_hops + 1, 12)):
            delay = 15 + (i - 3) * random.uniform(5, 15)
            if i == 8:  # 模拟瓶颈
                delay *= 3
                bottleneck_hop = {"hop_number": i, "ip": f"203.{random.randint(1, 255)}.{random.randint(1, 255)}.1", "reason": "highest_latency"}
            
            hops.append({
                "hop": i,
                "ip": f"203.{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 10)}",
                "hostname": None,
                "avg_rtt": delay,
                "status": "success"
            })
        
        # 最后一跳到达目标
        hops.append({
            "hop": len(hops) + 1,
            "ip": target,
            "hostname": None,
            "avg_rtt": hops[-1]["avg_rtt"] + random.uniform(1, 5),
            "status": "success"
        })
    
    # 计算网络路径分析
    total_latency = hops[-1]["avg_rtt"] if reached_target and hops[-1]["avg_rtt"] else 0
    major_delays = []
    
    for i in range(1, len(hops)):
        if hops[i]["avg_rtt"] and hops[i-1]["avg_rtt"]:
            delay_increase = hops[i]["avg_rtt"] - hops[i-1]["avg_rtt"]
            if delay_increase > 20:
                major_delays.append({
                    "between_hops": [hops[i-1]["hop"], hops[i]["hop"]],
                    "delay_increase": delay_increase,
                    "possible_cause": "wan_link" if delay_increase > 50 else "congestion"
                })
    
    # 生成后续建议
    next_suggested_actions = []
    if not reached_target and bottleneck_hop:
        next_suggested_actions.append({
            "action": "ping",
            "reason": "test_bottleneck_hop",
            "parameters": {
                "target": bottleneck_hop["ip"],
                "count": 10
            }
        })
    
    return {
        "code": 200,
        "message": "Traceroute completed",
        "data": {
            "test_id": f"trace_{int(time.time())}_{random.randint(1000, 9999)}",
            "target": target,
            "hops": [
                {
                    "hop": hop["hop"],
                    "ip": hop["ip"],
                    "hostname": hop["hostname"],
                    "rtt": [hop["avg_rtt"] * random.uniform(0.9, 1.1) for _ in range(3)] if hop["avg_rtt"] else [None, None, None],
                    "avg_rtt": hop["avg_rtt"],
                    "status": hop["status"]
                }
                for hop in hops
            ],
            "total_hops": len(hops),
            "reached_target": reached_target,
            "bottleneck_hop": bottleneck_hop,
            "network_path_analysis": {
                "total_latency": total_latency,
                "major_delays": major_delays
            },
            "status": "completed",
            "start_time": datetime.now().isoformat(),
            "end_time": (datetime.now() + timedelta(seconds=max_hops)).isoformat(),
            "next_suggested_actions": next_suggested_actions
        }
    }

@app.get("/metrics")
async def prometheus_metrics():
    """Prometheus监控指标"""
    metrics = f"""
# HELP network_device_status 网络设备状态
# TYPE network_device_status gauge
network_device_status{{device="gateway-router",type="router"}} 1
network_device_status{{device="core-switch",type="switch"}} 1
network_device_status{{device="file-server",type="server"}} 1

# HELP network_port_status 网络端口状态
# TYPE network_port_status gauge
network_port_status{{port="1",switch="core-switch"}} 1
network_port_status{{port="2",switch="core-switch"}} 1
network_port_status{{port="3",switch="core-switch"}} 0

# HELP network_bandwidth_utilization 网络带宽利用率
# TYPE network_bandwidth_utilization gauge
network_bandwidth_utilization{{interface="GigabitEthernet0/0"}} {random.uniform(20, 80)}
network_bandwidth_utilization{{interface="GigabitEthernet0/1"}} {random.uniform(10, 60)}

# HELP network_latency_ms 网络延迟
# TYPE network_latency_ms gauge
network_latency_ms{{source="192.168.1.1",target="192.168.1.2"}} {random.uniform(1, 5)}
network_latency_ms{{source="192.168.1.1",target="8.8.8.8"}} {random.uniform(15, 30)}
"""
    return metrics

@app.get("/api/network/devices", response_model=List[DeviceInfo])
async def get_network_devices():
    """获取网络设备列表"""
    await asyncio.sleep(0.1)  # 模拟网络延迟
    
    devices = []
    for device in MOCK_DEVICES:
        devices.append(DeviceInfo(
            ip=device["ip"],
            hostname=device["hostname"],
            device_type=device["device_type"],
            status=device["status"],
            uptime=device["uptime"]
        ))
    
    return devices

@app.get("/api/network/devices/{device_ip}")
async def get_device_details(device_ip: str = Path(..., description="设备IP地址")):
    """获取特定设备的详细信息"""
    await asyncio.sleep(0.2)
    
    device = next((d for d in MOCK_DEVICES if d["ip"] == device_ip), None)
    if not device:
        raise HTTPException(status_code=404, detail="设备未找到")
    
    # 添加实时数据
    device_details = device.copy()
    device_details.update({
        "timestamp": datetime.now().isoformat(),
        "response_time": f"{random.uniform(1, 10):.2f}ms",
        "packet_loss": f"{random.uniform(0, 2):.1f}%"
    })
    
    return device_details

@app.get("/api/network/topology")
async def get_network_topology():
    """获取网络拓扑结构"""
    await asyncio.sleep(0.3)
    
    devices = [DeviceInfo(
        ip=device["ip"],
        hostname=device["hostname"],
        device_type=device["device_type"],
        status=device["status"],
        uptime=device["uptime"]
    ) for device in MOCK_DEVICES]
    
    connections = [
        {"from": "192.168.1.1", "to": "192.168.1.2", "link_type": "ethernet", "status": "up"},
        {"from": "192.168.1.2", "to": "192.168.1.10", "link_type": "ethernet", "status": "up"},
        {"from": "192.168.1.1", "to": "internet", "link_type": "wan", "status": "up"}
    ]
    
    return NetworkTopology(devices=devices, connections=connections)

@app.post("/api/network/connectivity/test")
async def test_connectivity(test_request: ConnectivityTest):
    """执行网络连通性测试"""
    await asyncio.sleep(1.0)  # 模拟测试时间
    
    # 模拟不同的测试结果
    success_rate = random.uniform(85, 100)
    avg_latency = random.uniform(1, 50)
    
    if test_request.target_ip.startswith("192.168.1."):
        # 内网测试，通常成功率高，延迟低
        success_rate = random.uniform(95, 100)
        avg_latency = random.uniform(1, 5)
    elif test_request.target_ip in ["8.8.8.8", "114.114.114.114"]:
        # 外网DNS测试
        success_rate = random.uniform(90, 100)
        avg_latency = random.uniform(15, 30)
    
    return {
        "test_id": f"test_{int(time.time())}",
        "source_ip": test_request.source_ip,
        "target_ip": test_request.target_ip,
        "test_type": test_request.test_type,
        "packets_sent": test_request.packet_count,
        "packets_received": int(test_request.packet_count * success_rate / 100),
        "success_rate": f"{success_rate:.1f}%",
        "avg_latency": f"{avg_latency:.2f}ms",
        "min_latency": f"{avg_latency * 0.8:.2f}ms",
        "max_latency": f"{avg_latency * 1.5:.2f}ms",
        "status": "completed",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/switch/ports", response_model=List[PortInfo])
async def get_switch_ports(
    switch_ip: str = Query("192.168.1.2", description="交换机IP地址"),
    status_filter: Optional[str] = Query(None, description="端口状态过滤")
):
    """获取交换机端口信息"""
    await asyncio.sleep(0.2)
    
    ports = []
    for port in MOCK_PORTS:
        if status_filter and port["status"] != status_filter:
            continue
            
        ports.append(PortInfo(
            port_number=port["port_number"],
            port_name=port["port_name"],
            status=port["status"],
            speed=port["speed"],
            duplex=port["duplex"],
            vlan=port["vlan"]
        ))
    
    return ports

@app.get("/api/switch/ports/{port_number}")
async def get_port_details(
    port_number: int = Path(..., description="端口号"),
    switch_ip: str = Query("192.168.1.2", description="交换机IP地址")
):
    """获取特定端口的详细信息"""
    await asyncio.sleep(0.1)
    
    port = next((p for p in MOCK_PORTS if p["port_number"] == port_number), None)
    if not port:
        raise HTTPException(status_code=404, detail="端口未找到")
    
    # 添加详细统计信息
    port_details = port.copy()
    port_details.update({
        "switch_ip": switch_ip,
        "mac_address": f"00:1a:2b:3c:4d:{port_number:02x}",
        "rx_packets": random.randint(1000000, 10000000),
        "tx_packets": random.randint(1000000, 10000000),
        "rx_bytes": random.randint(100000000, 1000000000),
        "tx_bytes": random.randint(100000000, 1000000000),
        "errors": random.randint(0, 100),
        "collisions": random.randint(0, 50),
        "last_change": (datetime.now() - timedelta(hours=random.randint(1, 720))).isoformat()
    })
    
    return port_details

@app.post("/api/switch/ports/{port_number}/admin")
async def admin_port(
    port_number: int = Path(..., description="端口号"),
    action: str = Body(..., embed=True, description="操作: enable/disable")
):
    """管理端口状态"""
    await asyncio.sleep(0.5)
    
    if action not in ["enable", "disable"]:
        raise HTTPException(status_code=400, detail="无效的操作")
    
    new_status = "up" if action == "enable" else "admin-down"
    
    return {
        "port_number": port_number,
        "action": action,
        "new_status": new_status,
        "timestamp": datetime.now().isoformat(),
        "result": "success"
    }

@app.get("/api/monitoring/performance")
async def get_performance_metrics():
    """获取性能监控指标"""
    await asyncio.sleep(0.3)
    
    return {
        "timestamp": datetime.now().isoformat(),
        "network_utilization": {
            "wan_interface": f"{random.uniform(20, 80):.1f}%",
            "lan_interface": f"{random.uniform(30, 70):.1f}%"
        },
        "device_performance": [
            {
                "device_ip": device["ip"],
                "hostname": device["hostname"],
                "cpu_usage": f"{device.get('cpu_usage', random.uniform(5, 90)):.1f}%",
                "memory_usage": f"{device.get('memory_usage', random.uniform(20, 90)):.1f}%",
                "response_time": f"{random.uniform(1, 10):.2f}ms"
            }
            for device in MOCK_DEVICES
        ],
        "bandwidth_stats": {
            "total_bandwidth": "1Gbps",
            "used_bandwidth": f"{random.uniform(100, 800):.0f}Mbps",
            "peak_usage_today": f"{random.uniform(600, 950):.0f}Mbps",
            "avg_usage_24h": f"{random.uniform(200, 500):.0f}Mbps"
        }
    }

@app.get("/api/security/status")
async def get_security_status():
    """获取安全状态信息"""
    await asyncio.sleep(0.2)
    
    return {
        "timestamp": datetime.now().isoformat(),
        "firewall_status": "enabled",
        "intrusion_detection": "active",
        "recent_threats": random.randint(0, 5),
        "blocked_ips": [
            f"192.168.100.{random.randint(1, 254)}"
            for _ in range(random.randint(0, 3))
        ],
        "security_events": [
            {
                "event_id": f"sec_{i:04d}",
                "event_type": random.choice(["failed_login", "port_scan", "malware_detected"]),
                "source_ip": f"10.0.{random.randint(1, 255)}.{random.randint(1, 254)}",
                "severity": random.choice(["low", "medium", "high"]),
                "timestamp": (datetime.now() - timedelta(minutes=random.randint(1, 1440))).isoformat()
            }
            for i in range(random.randint(0, 10))
        ],
        "access_control": {
            "unauthorized_attempts": random.randint(0, 20),
            "successful_logins": random.randint(50, 200),
            "active_sessions": random.randint(5, 25)
        }
    }

@app.get("/api/diagnostics/run")
async def run_diagnostics(
    target: str = Query(..., description="诊断目标"),
    test_type: str = Query("comprehensive", description="测试类型")
):
    """运行网络诊断"""
    await asyncio.sleep(2.0)  # 模拟诊断时间
    
    diagnostic_results = {
        "diagnostic_id": f"diag_{int(time.time())}",
        "target": target,
        "test_type": test_type,
        "start_time": datetime.now().isoformat(),
        "duration": "2.1秒",
        "overall_status": random.choice(["healthy", "warning", "critical"]),
        "tests_performed": [
            {
                "test_name": "连通性测试",
                "status": "passed",
                "result": "目标可达",
                "details": {"latency": f"{random.uniform(1, 10):.2f}ms", "packet_loss": "0%"}
            },
            {
                "test_name": "DNS解析测试",
                "status": random.choice(["passed", "failed"]),
                "result": "解析正常" if random.random() > 0.2 else "解析失败",
                "details": {"dns_server": "192.168.1.2", "resolution_time": f"{random.uniform(10, 100):.0f}ms"}
            },
            {
                "test_name": "端口扫描",
                "status": "passed",
                "result": "开放端口检测完成",
                "details": {
                    "open_ports": [22, 80, 443, 8080],
                    "closed_ports": [21, 23, 25],
                    "filtered_ports": [135, 139, 445]
                }
            }
        ],
        "recommendations": [
            "建议定期检查网络设备状态",
            "监控带宽使用情况",
            "更新安全策略配置"
        ]
    }
    
    return diagnostic_results

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )