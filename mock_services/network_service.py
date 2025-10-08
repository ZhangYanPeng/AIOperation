"""
模拟网管系统服务
用于智能运维系统的接口调用测试
"""

from fastapi import FastAPI, HTTPException, Query, Path, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
import uvicorn
import random
import time
from datetime import datetime, timedelta
import json
import asyncio

app = FastAPI(
    title="模拟网管系统API",
    description="用于智能运维系统测试的模拟网管接口",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据模型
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

@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "service": "模拟网管系统",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": [
            "/api/network/devices",
            "/api/network/topology",
            "/api/network/connectivity/test",
            "/api/switch/ports",
            "/api/monitoring/performance",
            "/api/security/status"
        ]
    }

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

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