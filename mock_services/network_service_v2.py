"""
模拟网管系统服务 v2.1 - 级联自动执行版本
支持动态参数设置和智能建议
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
import uvicorn
import random
import time
from datetime import datetime, timedelta
import asyncio
from enum import Enum

app = FastAPI(
    title="模拟网管系统API v2.1",
    description="支持级联自动执行的智能运维网管接口",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 枚举类型
class ConnectivityStatus(str, Enum):
    FULLY_REACHABLE = "fully_reachable"
    REACHABLE_WITH_LOSS = "reachable_with_loss"
    BARELY_REACHABLE = "barely_reachable"
    UNREACHABLE = "unreachable"

# 请求模型
class DNSResolveRequest(BaseModel):
    domain: str = Field(..., description="要解析的域名")
    record_type: str = Field("A", description="DNS记录类型")
    dns_server: str = Field("auto", description="DNS服务器")
    timeout: int = Field(5, description="超时时间")

class PingRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    count: int = Field(5, description="ping包数量")
    timeout: int = Field(3, description="超时时间")

class TracerouteRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    max_hops: int = Field(30, description="最大跳数")
    timeout: int = Field(3, description="超时时间")

class PortScanRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    ports: List[int] = Field(..., description="要扫描的端口列表")
    scan_type: str = Field("tcp", description="扫描类型")
    timeout: int = Field(3, description="超时时间")

@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "模拟网管系统 v2.1",
        "version": "2.1.0",
        "status": "running",
        "features": ["级联自动执行", "动态参数设置", "AI智能建议"],
        "endpoints": [
            "/api/v1/dns/resolve",
            "/api/v1/connectivity/ping",
            "/api/v1/connectivity/traceroute", 
            "/api/v1/connectivity/port-scan",
            "/api/v1/devices",
            "/api/v1/devices/{device_id}/ports",
            "/api/v1/ip-management/ip-address/{ip_address}"
        ]
    }

@app.post("/api/v1/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    """DNS解析接口"""
    await asyncio.sleep(random.uniform(0.1, 0.5))
    
    # 模拟不同域名的解析结果
    mock_domains = {
        "www.example.com": {
            "8.8.8.8": ["93.184.216.34", "93.184.216.35"],
            "1.1.1.1": ["198.51.100.10", "198.51.100.11"]
        },
        "www.company.com": {
            "8.8.8.8": ["203.123.45.67", "203.123.45.68"],
            "1.1.1.1": ["198.51.100.10", "198.51.100.11"]
        }
    }
    
    domain = request.domain.lower()
    dns_server = request.dns_server if request.dns_server != "auto" else "8.8.8.8"
    
    if domain in mock_domains and dns_server in mock_domains[domain]:
        resolved_ips = mock_domains[domain][dns_server]
    else:
        resolved_ips = [f"192.168.1.{random.randint(100, 200)}"]
    
    return {
        "code": 200,
        "message": "DNS resolution completed",
        "data": {
            "query_id": f"dns_{int(time.time())}_{random.randint(1000, 9999)}",
            "domain": request.domain,
            "resolved_ips": resolved_ips,
            "primary_ip": resolved_ips[0],  # 用于后续自动化步骤
            "dns_server_used": dns_server,
            "query_time": datetime.now().isoformat(),
            "response_time_ms": random.randint(20, 100)
        }
    }

@app.post("/api/v1/connectivity/ping")
async def connectivity_ping(request: PingRequest):
    """Ping连通性测试"""
    await asyncio.sleep(random.uniform(0.5, 2.0))
    
    target = request.target
    count = request.count
    
    # 模拟不同网络环境的连通性
    if target.startswith("192.168.1."):
        packet_loss_rate = random.uniform(0, 0.05)
        avg_rtt = random.uniform(1, 5)
    elif target.startswith("203.123.45."):
        # 模拟问题IP，连通性差
        packet_loss_rate = random.uniform(0.8, 1.0)
        avg_rtt = random.uniform(50, 100) if packet_loss_rate < 1.0 else 0
    else:
        packet_loss_rate = random.uniform(0, 0.3)
        avg_rtt = random.uniform(10, 80)
    
    packets_received = int(count * (1 - packet_loss_rate))
    
    # 确定连通性状态
    if packet_loss_rate <= 0.05:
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
            "parameters": {"target": target}
        })
    elif connectivity_status == ConnectivityStatus.REACHABLE_WITH_LOSS:
        next_suggested_actions.append({
            "action": "traceroute",
            "reason": "high_packet_loss",
            "parameters": {"target": target}
        })
    
    return {
        "code": 200,
        "message": "Ping test completed",
        "data": {
            "test_id": f"ping_{int(time.time())}_{random.randint(1000, 9999)}",
            "target": target,
            "packets_sent": count,
            "packets_received": packets_received,
            "packet_loss": f"{packet_loss_rate * 100:.1f}%",
            "packet_loss_rate": packet_loss_rate,
            "avg_rtt": avg_rtt if packets_received > 0 else None,
            "connectivity_status": connectivity_status.value,
            "next_suggested_actions": next_suggested_actions
        }
    }

@app.post("/api/v1/connectivity/traceroute")
async def connectivity_traceroute(request: TracerouteRequest):
    """路由跟踪测试"""
    await asyncio.sleep(random.uniform(2.0, 5.0))
    
    target = request.target
    
    # 模拟路由路径
    hops = [
        {"hop": 1, "ip": "192.168.1.1", "hostname": "gateway.local", "avg_rtt": 1.2},
        {"hop": 2, "ip": "10.0.0.1", "hostname": None, "avg_rtt": 5.4},
        {"hop": 3, "ip": "172.16.1.1", "hostname": "isp-gateway", "avg_rtt": 15.2}
    ]
    
    reached_target = True
    bottleneck_hop = None
    
    if target.startswith("203.123.45."):
        # 模拟不可达的目标
        reached_target = False
        bottleneck_hop = {"hop_number": 3, "ip": "172.16.1.1", "reason": "last_reachable_hop"}
        hops.append({"hop": 4, "ip": None, "hostname": None, "avg_rtt": None})
    else:
        # 模拟到达目标
        hops.append({"hop": 4, "ip": target, "hostname": None, "avg_rtt": 25.1})
    
    return {
        "code": 200,
        "message": "Traceroute completed",
        "data": {
            "test_id": f"trace_{int(time.time())}_{random.randint(1000, 9999)}",
            "target": target,
            "reached_target": reached_target,
            "bottleneck_hop": bottleneck_hop,
            "hops": hops,
            "next_suggested_actions": [
                {
                    "action": "ping",
                    "reason": "test_bottleneck_hop",
                    "parameters": {"target": bottleneck_hop["ip"]}
                }
            ] if bottleneck_hop else []
        }
    }

@app.post("/api/v1/connectivity/port-scan")
async def connectivity_port_scan(request: PortScanRequest):
    """端口扫描测试"""
    await asyncio.sleep(random.uniform(1.0, 3.0))
    
    target = request.target
    ports = request.ports
    
    results = []
    open_port_list = []
    
    for port in ports:
        status = "open" if port in [22, 80, 443] and random.random() > 0.3 else "closed"
        service = {22: "ssh", 80: "http", 443: "https"}.get(port, "unknown")
        
        if status == "open":
            open_port_list.append(port)
            
        results.append({
            "port": port,
            "status": status,
            "service": service
        })
    
    next_suggested_actions = []
    if 80 in open_port_list:
        next_suggested_actions.append({
            "action": "http_check",
            "reason": "verify_web_service",
            "parameters": {"url": f"http://{target}"}
        })
    
    return {
        "code": 200,
        "message": "Port scan completed",
        "data": {
            "test_id": f"portscan_{int(time.time())}_{random.randint(1000, 9999)}",
            "target": target,
            "summary": {
                "open_port_list": open_port_list,
                "service_summary": {r["service"]: "available" if r["status"] == "open" else "unavailable" for r in results}
            },
            "results": results,
            "next_suggested_actions": next_suggested_actions
        }
    }

@app.get("/api/v1/devices")
async def get_devices(device_type: Optional[str] = None, status: Optional[str] = None):
    """获取设备列表"""
    await asyncio.sleep(0.2)
    
    mock_devices = [
        {
            "device_id": "SW-001",
            "device_name": "Core Switch 01",
            "device_type": "switch",
            "ip_address": "192.168.1.10",
            "status": "online",
            "health_score": random.randint(60, 100),
            "uptime": random.randint(100000, 2000000)
        },
        {
            "device_id": "RT-001", 
            "device_name": "Gateway Router",
            "device_type": "router",
            "ip_address": "192.168.1.1",
            "status": "online",
            "health_score": random.randint(80, 100),
            "uptime": random.randint(100000, 2000000)
        }
    ]
    
    # 过滤设备
    devices = mock_devices
    if device_type:
        devices = [d for d in devices if d["device_type"] == device_type]
    if status:
        devices = [d for d in devices if d["status"] == status]
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "devices": devices,
            "total_count": len(devices)
        }
    }

@app.get("/api/v1/devices/{device_id}/ports")
async def get_device_ports(device_id: str, status: Optional[str] = None):
    """获取设备端口状态"""
    await asyncio.sleep(0.2)
    
    # 模拟端口数据
    ports = []
    problem_ports = []
    
    for i in range(1, 25):
        port_status = random.choice(["up", "down", "admin-down"])
        errors_in = random.randint(0, 2000) if port_status == "up" else 0
        
        if errors_in > 1000:
            problem_ports.append(f"Gi0/{i}")
        
        if not status or port_status == status:
            ports.append({
                "port_id": f"Gi0/{i}",
                "port_name": f"GigabitEthernet0/{i}",
                "status": port_status,
                "statistics": {
                    "errors_in": errors_in,
                    "errors_out": random.randint(0, 100)
                }
            })
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "device_id": device_id,
            "ports": ports,
            "problem_ports_list": problem_ports,
            "error_threshold_exceeded": len(problem_ports) > 0
        }
    }

@app.get("/api/v1/ip-management/ip-address/{ip_address}")
async def get_ip_address_info(ip_address: str):
    """获取IP地址信息"""
    await asyncio.sleep(0.1)
    
    # 模拟IP地址信息
    return {
        "code": 200,
        "message": "success",
        "data": {
            "ip_address": ip_address,
            "status": "assigned",
            "availability_status": "in_use",
            "device_info": {
                "hostname": f"device-{ip_address.split('.')[-1]}",
                "mac_address": f"00:1a:2b:3c:4d:{random.randint(10, 99):02x}",
                "online_status": "online"
            },
            "connectivity_info": {
                "reachable": True,
                "avg_response_time": random.uniform(1, 10)
            }
        }
    }

if __name__ == "__main__":
    uvicorn.run(
        "network_service_v2:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )