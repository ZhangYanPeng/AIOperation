"""
增强模拟网管系统服务 v3.0
支持文本到接口转换的完整API集合
实现设计文档中的所有核心接口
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
    title="增强模拟网管系统API v3.0",
    description="支持智能文本到接口转换的完整网管接口集合",
    version="3.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求模型定义
class DNSResolveRequest(BaseModel):
    domain: str = Field(..., description="要解析的域名")
    record_type: str = Field("A", description="DNS记录类型")
    dns_server: str = Field("auto", description="DNS服务器")
    timeout: int = Field(5, description="超时时间")

class PingRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    count: int = Field(10, description="ping包数量")
    timeout: int = Field(5, description="超时时间")

class HTTPCheckRequest(BaseModel):
    url: str = Field(..., description="要检查的URL")
    method: str = Field("GET", description="HTTP方法")
    timeout: int = Field(10, description="超时时间")

class PortScanRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    ports: str = Field("80,443,22,23,21", description="要扫描的端口列表")

class TracerouteRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    max_hops: int = Field(30, description="最大跳数")

class PortConfigRequest(BaseModel):
    admin_status: Optional[str] = Field(None, description="管理状态")
    description: Optional[str] = Field(None, description="端口描述")


# 智能数据生成器
class SmartDataGenerator:
    """智能数据生成器 - 基于参数生成一致性测试数据"""
    
    @staticmethod
    def generate_dns_response(domain: str) -> dict:
        """生成DNS解析响应"""
        if "fail" in domain.lower():
            return {
                "code": 500,
                "message": "DNS resolution failed",
                "data": None
            }
        
        # 基于域名哈希生成一致的IP
        ip_suffix = hash(domain) % 200 + 34
        primary_ip = f"93.184.216.{ip_suffix}"
        
        return {
            "code": 200,
            "message": "DNS resolution completed",
            "data": {
                "query_id": f"dns_{int(time.time())}_001",
                "domain": domain,
                "record_type": "A",
                "status": "success",
                "records": [
                    {"type": "A", "value": primary_ip, "ttl": 3600},
                    {"type": "A", "value": f"93.184.216.{ip_suffix + 1}", "ttl": 3600}
                ],
                "resolved_ips": [primary_ip, f"93.184.216.{ip_suffix + 1}"],
                "primary_ip": primary_ip,
                "dns_server_used": "8.8.8.8",
                "query_time": datetime.now().isoformat(),
                "response_time_ms": random.randint(20, 100)
            }
        }
    
    @staticmethod
    def generate_ping_response(target: str) -> dict:
        """生成Ping连通性测试响应"""
        # 特殊IP模拟不同网络状况
        if target.endswith(".100"):
            # 完全不通
            status = "unreachable"
            loss_rate = 1.0
            avg_rtt = None
        elif target.endswith(".200"):
            # 连通性差
            status = "barely_reachable"
            loss_rate = 0.8
            avg_rtt = 250.5
        elif "fail" in target:
            status = "unreachable"
            loss_rate = 1.0
            avg_rtt = None
        else:
            # 正常连通
            status = "fully_reachable"
            loss_rate = random.uniform(0.0, 0.05)
            avg_rtt = random.uniform(10, 50)
        
        return {
            "code": 200,
            "message": "Ping test completed",
            "data": {
                "target": target,
                "packets_sent": 10,
                "packets_received": int(10 * (1 - loss_rate)),
                "packet_loss": f"{loss_rate * 100:.1f}%",
                "packet_loss_rate": loss_rate,
                "avg_rtt": avg_rtt,
                "connectivity_status": status,
                "timestamp": datetime.now().isoformat()
            }
        }
    
    @staticmethod
    def generate_http_response(url: str) -> dict:
        """生成HTTP检查响应"""
        if "error" in url.lower() or "fail" in url.lower():
            return {
                "code": 200,
                "message": "HTTP check completed",
                "data": {
                    "url": url,
                    "status_code": 0,
                    "availability_status": "unreachable",
                    "response_time_ms": None,
                    "error": "Connection timeout",
                    "timestamp": datetime.now().isoformat()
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
                    "response_time_ms": random.randint(8000, 15000),
                    "timestamp": datetime.now().isoformat()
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
                    "response_time_ms": random.randint(200, 1000),
                    "timestamp": datetime.now().isoformat()
                }
            }
    
    @staticmethod
    def generate_device_status(device_id: str) -> dict:
        """生成设备状态响应"""
        if "fail" in device_id.lower():
            health_score = random.randint(20, 50)
            cpu_usage = random.uniform(80, 95)
            status = "degraded"
        else:
            health_score = random.randint(70, 95)
            cpu_usage = random.uniform(10, 60)
            status = "online"
        
        return {
            "code": 200,
            "message": "Device status retrieved",
            "data": {
                "device_id": device_id,
                "device_name": f"Network Device {device_id}",
                "device_type": "switch" if device_id.startswith("SW") else "router",
                "status": status,
                "health_score": health_score,
                "cpu_usage": round(cpu_usage, 1),
                "memory_usage": round(random.uniform(30, 80), 1),
                "temperature": round(random.uniform(35, 65), 1),
                "uptime": f"{random.randint(1, 365)}天{random.randint(0, 23)}小时",
                "last_update": datetime.now().isoformat()
            }
        }
    
    @staticmethod
    def generate_port_status(device_id: str, status_filter: str = "all") -> dict:
        """生成端口状态响应"""
        total_ports = random.randint(24, 48)
        ports = []
        problem_ports = []
        
        for i in range(1, total_ports + 1):
            port_id = f"Gi0/{i}"
            
            # 15号端口特别容易出问题
            if i == 15 or ("fail" in device_id.lower() and random.random() < 0.3):
                port_status = "down"
                errors_in = random.randint(100, 1000)
                errors_out = random.randint(20, 100)
                problem_ports.append(port_id)
            else:
                port_status = "up"
                errors_in = random.randint(0, 10)
                errors_out = random.randint(0, 5)
            
            port_data = {
                "port_id": port_id,
                "port_name": f"GigabitEthernet0/{i}",
                "port_type": "ethernet",
                "status": port_status,
                "admin_status": "up",
                "speed": "1000Mbps",
                "duplex": "full",
                "vlan_id": random.randint(1, 100),
                "last_change": (datetime.now() - timedelta(hours=random.randint(1, 24))).isoformat(),
                "statistics": {
                    "bytes_in": random.randint(1000000, 1000000000),
                    "bytes_out": random.randint(500000, 500000000),
                    "packets_in": random.randint(1000, 1000000),
                    "packets_out": random.randint(500, 500000),
                    "errors_in": errors_in,
                    "errors_out": errors_out
                }
            }
            
            # 根据状态过滤
            if status_filter == "all" or port_status == status_filter:
                ports.append(port_data)
        
        return {
            "code": 200,
            "message": "Port status retrieved",
            "data": {
                "device_id": device_id,
                "total_ports": total_ports,
                "ports": ports,
                "problem_ports_list": problem_ports,
                "error_threshold_exceeded": len(problem_ports) > 0,
                "timestamp": datetime.now().isoformat()
            }
        }


# API路由定义
@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "service": "增强模拟网管系统 v3.0",
        "version": "3.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "features": [
            "文本到接口智能转换",
            "级联自动执行支持",
            "动态参数生成",
            "故障场景模拟",
            "一致性数据生成"
        ],
        "supported_apis": [
            "POST /api/v1/dns/resolve - DNS解析服务",
            "POST /api/v1/connectivity/ping - 连通性测试",
            "POST /api/v1/connectivity/http-check - HTTP服务检查",
            "POST /api/v1/connectivity/port-scan - 端口扫描",
            "POST /api/v1/connectivity/traceroute - 路由跟踪",
            "GET /api/v1/devices/{id}/status - 设备状态查询",
            "GET /api/v1/devices/{id}/ports - 端口状态查询",
            "PUT /api/v1/devices/{id}/ports/{port}/config - 端口配置",
            "GET /api/v1/ip-management/subnets - 子网信息",
            "GET /api/v1/ip-management/ip-address/{ip} - IP地址信息"
        ]
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "uptime": "模拟运行中"
    }


# DNS解析接口
@app.post("/api/v1/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    """DNS域名解析服务"""
    return SmartDataGenerator.generate_dns_response(request.domain)


# 连通性测试接口
@app.post("/api/v1/connectivity/ping")
async def connectivity_ping(request: PingRequest):
    """网络连通性测试"""
    return SmartDataGenerator.generate_ping_response(request.target)


# HTTP服务检查接口
@app.post("/api/v1/connectivity/http-check")
async def http_check(request: HTTPCheckRequest):
    """HTTP服务可用性检查"""
    return SmartDataGenerator.generate_http_response(request.url)


# 端口扫描接口
@app.post("/api/v1/connectivity/port-scan")
async def port_scan(request: PortScanRequest):
    """端口扫描服务"""
    target = request.target
    ports = [int(p.strip()) for p in request.ports.split(",")]
    
    # 模拟端口开放情况
    open_ports = []
    service_map = {80: "HTTP", 443: "HTTPS", 22: "SSH", 23: "Telnet", 21: "FTP", 25: "SMTP", 53: "DNS"}
    
    for port in ports:
        # 常用端口有80%概率开放
        if port in [80, 443, 22] and random.random() < 0.8:
            open_ports.append(port)
        elif random.random() < 0.3:
            open_ports.append(port)
    
    service_list = [f"{service_map.get(p, 'unknown')}({p})" for p in open_ports]
    
    return {
        "code": 200,
        "message": "Port scan completed",
        "data": {
            "target": target,
            "scanned_ports": ports,
            "open_port_list": open_ports,
            "service_summary": ", ".join(service_list),
            "scan_time_ms": random.randint(500, 2000),
            "timestamp": datetime.now().isoformat()
        }
    }


# 路由跟踪接口
@app.post("/api/v1/connectivity/traceroute")
async def traceroute(request: TracerouteRequest):
    """路由跟踪服务"""
    target = request.target
    max_hops = min(request.max_hops, 30)
    
    # 生成路由跳数
    hops = []
    for i in range(1, random.randint(3, min(8, max_hops))):
        hop_ip = f"192.168.{i}.1"
        hops.append({
            "hop": i,
            "ip": hop_ip,
            "hostname": f"router-{i}.local",
            "rtt": [round(random.uniform(5, 50), 2) for _ in range(3)]
        })
    
    return {
        "code": 200,
        "message": "Traceroute completed",
        "data": {
            "target": target,
            "hops": hops,
            "total_hops": len(hops),
            "destination_reached": random.choice([True, False]),
            "timestamp": datetime.now().isoformat()
        }
    }


# 设备状态查询接口
@app.get("/api/v1/devices/{device_id}/status")
async def get_device_status(device_id: str):
    """获取设备状态信息"""
    return SmartDataGenerator.generate_device_status(device_id)


# 设备端口状态查询接口
@app.get("/api/v1/devices/{device_id}/ports")
async def get_device_ports(
    device_id: str, 
    status: str = Query("all", description="端口状态过滤")
):
    """获取设备端口状态"""
    return SmartDataGenerator.generate_port_status(device_id, status)


# 端口配置接口
@app.put("/api/v1/devices/{device_id}/ports/{port_id}/config")
async def configure_port(
    device_id: str, 
    port_id: str, 
    config: PortConfigRequest
):
    """配置端口参数"""
    return {
        "code": 200,
        "message": "Port configuration updated successfully",
        "data": {
            "device_id": device_id,
            "port_id": port_id,
            "config_applied": True,
            "changes": config.dict(exclude_unset=True),
            "timestamp": datetime.now().isoformat()
        }
    }


# IP地址管理接口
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
                    "used_ips": random.randint(50, 200),
                    "available_ips": 254 - random.randint(50, 200)
                },
                {
                    "subnet_id": "10.0.0.0/24",
                    "vlan_id": 200,
                    "gateway": "10.0.0.1",
                    "dhcp_range": "10.0.0.50-10.0.0.150",
                    "utilization_level": random.choice(["low", "normal", "high"]),
                    "total_ips": 254,
                    "used_ips": random.randint(20, 100),
                    "available_ips": 254 - random.randint(20, 100)
                }
            ],
            "timestamp": datetime.now().isoformat()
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
            "status": random.choice(["available", "in_use", "reserved", "conflict"]),
            "mac_address": f"00:1a:2b:{random.randint(10,99):02x}:{random.randint(10,99):02x}:{random.randint(10,99):02x}",
            "hostname": f"host-{ip_address.split('.')[-1]}",
            "device_type": random.choice(["server", "workstation", "printer", "switch", "router"]),
            "assignment_type": random.choice(["static", "dhcp", "reserved"]),
            "assigned_at": (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
            "last_seen": datetime.now().isoformat()
        }
    }


# 设备列表接口
@app.get("/api/v1/devices")
async def get_devices(
    device_type: str = Query("all", description="设备类型过滤"),
    status: str = Query("all", description="设备状态过滤")
):
    """获取设备列表"""
    devices = [
        {
            "device_id": "SW-001",
            "device_name": "Core Switch 1",
            "device_type": "switch",
            "ip_address": "192.168.1.2",
            "status": "online",
            "location": "机房A-01"
        },
        {
            "device_id": "SW-002", 
            "device_name": "Access Switch 2",
            "device_type": "switch",
            "ip_address": "192.168.1.3",
            "status": "online",
            "location": "机房A-02"
        },
        {
            "device_id": "RTR-001",
            "device_name": "Gateway Router",
            "device_type": "router", 
            "ip_address": "192.168.1.1",
            "status": "online",
            "location": "机房A-00"
        }
    ]
    
    # 应用过滤
    if device_type != "all":
        devices = [d for d in devices if d["device_type"] == device_type]
    if status != "all":
        devices = [d for d in devices if d["status"] == status]
    
    return {
        "code": 200,
        "message": "Device list retrieved",
        "data": {
            "devices": devices,
            "total_count": len(devices),
            "timestamp": datetime.now().isoformat()
        }
    }


if __name__ == "__main__":
    uvicorn.run(
        "enhanced_network_service:app",
        host="0.0.0.0",
        port=8003,
        reload=True,
        log_level="info"
    )