"""
模拟网管系统 - 简化版本
提供核心API接口实现，支持智能运维系统的自动化测试
"""
import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# 数据模型定义
class PingRequest(BaseModel):
    target: str = Field(..., description="目标IP地址")
    count: int = Field(5, description="PING包数量")
    timeout: int = Field(3, description="超时时间")

class PortConfigRequest(BaseModel):
    admin_status: Optional[str] = Field(None, description="管理状态")

# 模拟数据存储
class MockDataStorage:
    def __init__(self):
        self.devices = {
            "SW-001": {
                "device_id": "SW-001",
                "device_name": "Core Switch 01",
                "status": "online",
                "health_score": 95,
                "cpu_usage": 25.6,
                "memory_usage": 45.2,
                "temperature": 42.5,
                "ports": [
                    {
                        "port_id": "Gi0/15",
                        "status": "down",
                        "admin_status": "up",
                        "last_change": "2024-01-15T10:30:00Z"
                    },
                    {
                        "port_id": "Gi0/1", 
                        "status": "up",
                        "admin_status": "up",
                        "last_change": "2024-01-15T08:00:00Z"
                    }
                ]
            }
        }

# 创建模拟数据存储实例
mock_data = MockDataStorage()

# 创建FastAPI应用
app = FastAPI(title="模拟网管系统API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def simulate_delay():
    """模拟网络延迟"""
    time.sleep(random.uniform(0.05, 0.3))

@app.get("/")
async def root():
    return {"service": "Mock Network Manager API", "status": "running"}

@app.post("/api/v1/connectivity/ping")
async def ping_test(request: PingRequest):
    """执行PING连通性测试"""
    simulate_delay()
    
    # 模拟不同IP的连通性结果
    if request.target == "192.168.1.100":
        # 模拟故障IP - 100%丢包
        return {
            "code": 200,
            "message": "Ping test completed",
            "data": {
                "target": request.target,
                "packets_sent": request.count,
                "packets_received": 0,
                "packet_loss": "100%",
                "status": "failed"
            }
        }
    else:
        # 模拟正常IP
        packets_received = max(0, request.count - random.randint(0, 1))
        packet_loss = ((request.count - packets_received) / request.count) * 100
        
        return {
            "code": 200,
            "message": "Ping test completed", 
            "data": {
                "target": request.target,
                "packets_sent": request.count,
                "packets_received": packets_received,
                "packet_loss": f"{packet_loss:.1f}%",
                "avg_rtt": round(random.uniform(1.0, 10.0), 1),
                "status": "success" if packet_loss < 100 else "failed"
            }
        }

@app.get("/api/v1/devices/{device_id}/ports")
async def get_device_ports(
    device_id: str = Path(...),
    status: str = Query("all")
):
    """获取设备端口状态"""
    simulate_delay()
    
    if device_id not in mock_data.devices:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    
    device = mock_data.devices[device_id]
    ports = device["ports"]
    
    if status != "all":
        ports = [p for p in ports if p["status"] == status]
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "device_id": device_id,
            "ports": ports
        }
    }

@app.put("/api/v1/devices/{device_id}/ports/{port_id}/config")
async def configure_port(
    request: PortConfigRequest,
    device_id: str = Path(...),
    port_id: str = Path(...)
):
    """配置端口参数"""
    simulate_delay()
    
    if device_id not in mock_data.devices:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    
    device = mock_data.devices[device_id]
    
    # 查找端口
    port = None
    for p in device["ports"]:
        if p["port_id"] == port_id:
            port = p
            break
    
    if not port:
        raise HTTPException(status_code=404, detail=f"Port {port_id} not found")
    
    # 应用配置
    if request.admin_status:
        port["admin_status"] = request.admin_status
        # 模拟端口重启后恢复
        if request.admin_status == "up":
            port["status"] = "up"
        port["last_change"] = datetime.now().isoformat() + "Z"
    
    return {
        "code": 200,
        "message": "Port configuration updated successfully",
        "data": {
            "port_id": port_id,
            "config_applied": True
        }
    }

@app.get("/api/v1/devices/{device_id}/status")
async def get_device_status(device_id: str = Path(...)):
    """获取设备状态"""
    simulate_delay()
    
    if device_id not in mock_data.devices:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    
    device = mock_data.devices[device_id]
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "device_id": device_id,
            "status": device["status"],
            "health_score": device["health_score"],
            "system_info": {
                "cpu_usage": device["cpu_usage"],
                "memory_usage": device["memory_usage"],
                "temperature": device["temperature"]
            }
        }
    }

@app.get("/api/v1/ip-management/ip-address/{ip_address}")
async def get_ip_info(ip_address: str = Path(...)):
    """获取IP地址信息"""
    simulate_delay()
    
    # 模拟IP地址信息
    if ip_address == "192.168.1.100":
        return {
            "code": 200,
            "message": "success",
            "data": {
                "ip_address": ip_address,
                "status": "assigned",
                "assignment_type": "static",
                "device_info": {
                    "hostname": "server-01",
                    "mac_address": "00:1a:2b:3c:4d:5e"
                }
            }
        }
    else:
        return {
            "code": 200,
            "message": "success", 
            "data": {
                "ip_address": ip_address,
                "status": "available",
                "assignment_type": "dynamic"
            }
        }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)