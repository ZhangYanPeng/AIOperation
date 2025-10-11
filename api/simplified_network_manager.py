"""
简化版网管API - 完全符合设计文档的最小参数版本

设计原则：
1. 每个接口最多保留1-2个核心参数
2. 统一响应格式 - 标准化的响应结构
3. 语义化字段命名 - 字段命名清晰表达业务含义
4. 与知识库驱动的解析系统完全对齐

接口简化对比：
- DNS解析：只需domain参数，响应4个核心字段
- Ping测试：只需target参数，响应3个核心字段
- HTTP检查：只需url参数，响应4个核心字段
"""

from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import random
import hashlib
from datetime import datetime
from typing import List, Optional

app = FastAPI(
    title="简化网管API系统",
    description="完全符合智能诊断系统设计要求的简化版网管接口",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 请求模型定义 ====================

class DNSResolveRequest(BaseModel):
    """DNS解析请求 - 最小参数设计"""
    domain: str
    
    class Config:
        schema_extra = {
            "example": {
                "domain": "www.example.com"
            }
        }

class PingTestRequest(BaseModel):
    """Ping测试请求 - 最小参数设计"""
    target: str
    
    class Config:
        schema_extra = {
            "example": {
                "target": "192.168.1.100"
            }
        }

class HTTPCheckRequest(BaseModel):
    """HTTP检查请求 - 最小参数设计"""
    url: str
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://www.example.com"
            }
        }

# ==================== 智能数据生成器 ====================

class NetworkAPISimulator:
    """
    智能网络API模拟器
    
    特点：
    - 基于输入生成一致性数据
    - 支持故障场景模拟
    - 响应格式完全标准化
    """
    
    @staticmethod
    def _generate_consistent_ip(domain: str) -> str:
        """基于域名生成一致的IP地址"""
        hash_value = int(hashlib.md5(domain.encode()).hexdigest()[:6], 16)
        return f"93.184.{(hash_value >> 8) % 256}.{hash_value % 256}"
    
    @staticmethod
    def dns_resolve(domain: str) -> dict:
        """
        DNS解析 - 简化到4个核心字段
        
        设计对比：
        简化前：15个字段（包含详细记录、查询ID、服务器信息等）
        简化后：4个核心字段（状态、主IP、IP列表、响应时间）
        
        响应格式与knowledge_base/parsing/api_parsing_dns.md完全对齐
        """
        # 故障场景模拟
        if any(keyword in domain.lower() for keyword in ["fail", "error", "timeout", "invalid"]):
            return {
                "status": "failed",
                "primary_ip": None,
                "resolved_ips": [],
                "response_time": None
            }
        
        # 生成一致性数据
        primary_ip = NetworkAPISimulator._generate_consistent_ip(domain)
        secondary_ip = NetworkAPISimulator._generate_consistent_ip(domain + ".secondary")
        
        # 基于域名哈希生成响应时间
        response_time = 20 + (hash(domain) % 80)
        
        return {
            "status": "success",
            "primary_ip": primary_ip,
            "resolved_ips": [primary_ip, secondary_ip],
            "response_time": response_time
        }
    
    @staticmethod
    def ping_test(target: str) -> dict:
        """
        Ping测试 - 简化到3个核心字段
        
        设计对比：
        简化前：包含详细统计、单包结果、建议操作等15+字段
        简化后：3个核心字段（连通状态、丢包率、平均时延）
        
        响应格式与knowledge_base/parsing/api_parsing_ping.md完全对齐
        """
        # 故障场景模拟
        if any(keyword in target for keyword in [".100", "fail", "unreachable", "timeout"]):
            return {
                "connectivity_status": "unreachable",
                "packet_loss_rate": 1.0,
                "avg_rtt": None
            }
        
        if any(keyword in target for keyword in [".200", "slow", "poor"]):
            return {
                "connectivity_status": "partial",
                "packet_loss_rate": round(random.uniform(0.3, 0.7), 2),
                "avg_rtt": round(random.uniform(100, 300), 1)
            }
        
        # 正常场景
        loss_rate = round(random.uniform(0.0, 0.05), 3)
        avg_rtt = round(random.uniform(5, 50), 1)
        
        return {
            "connectivity_status": "reachable",
            "packet_loss_rate": loss_rate,
            "avg_rtt": avg_rtt
        }
    
    @staticmethod
    def http_check(url: str) -> dict:
        """
        HTTP检查 - 简化到4个核心字段
        
        设计对比：
        简化前：包含SSL信息、重定向、性能指标、安全分析等20+字段
        简化后：4个核心字段（HTTP状态码、可用性、响应时间、错误信息）
        
        响应格式与knowledge_base/parsing/api_parsing_http.md完全对齐
        """
        # 故障场景模拟
        if any(keyword in url.lower() for keyword in ["fail", "error", "timeout"]):
            return {
                "http_status_code": 0,
                "availability": "unreachable",
                "response_time": None,
                "error_message": "Connection timeout"
            }
        
        if "404" in url or "notfound" in url.lower():
            return {
                "http_status_code": 404,
                "availability": "unavailable",
                "response_time": random.randint(100, 500),
                "error_message": "Page not found"
            }
        
        if "500" in url or "servererror" in url.lower():
            return {
                "http_status_code": 500,
                "availability": "unavailable", 
                "response_time": random.randint(200, 800),
                "error_message": "Internal server error"
            }
        
        if "slow" in url.lower():
            return {
                "http_status_code": 200,
                "availability": "degraded",
                "response_time": random.randint(5000, 10000),
                "error_message": None
            }
        
        # 正常场景
        return {
            "http_status_code": 200,
            "availability": "available",
            "response_time": random.randint(200, 1500),
            "error_message": None
        }

# ==================== API端点定义 ====================

@app.get("/")
async def api_info():
    """API信息和特性说明"""
    return {
        "service": "简化网管API系统",
        "version": "2.0.0",
        "status": "running",
        "design_principles": [
            "最小参数设计（每接口1个核心参数）",
            "标准响应格式（3-4个核心字段）",
            "语义化字段命名",
            "知识库完全对齐"
        ],
        "simplification_comparison": {
            "dns_resolve": {
                "before": "15+ fields including query details, server info, records",
                "after": "4 core fields: status, primary_ip, resolved_ips, response_time",
                "reduction": "75% field reduction"
            },
            "ping_test": {
                "before": "15+ fields including packet details, suggestions, statistics", 
                "after": "3 core fields: connectivity_status, packet_loss_rate, avg_rtt",
                "reduction": "80% field reduction"
            },
            "http_check": {
                "before": "20+ fields including SSL, redirects, performance metrics",
                "after": "4 core fields: http_status_code, availability, response_time, error_message",
                "reduction": "80% field reduction"
            }
        },
        "endpoints": {
            "dns_resolve": "POST /api/dns/resolve",
            "ping_test": "POST /api/ping/test", 
            "http_check": "POST /api/http/check"
        },
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system": "simplified_network_api",
        "version": "2.0.0"
    }

@app.post("/api/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    """
    DNS域名解析 - 简化版
    
    输入参数：仅需domain（域名）
    输出字段：4个核心字段
    - status: 解析状态（success/failed）
    - primary_ip: 主要IP地址
    - resolved_ips: 解析到的IP地址列表
    - response_time: 响应时间（毫秒）
    
    完全符合设计文档的最小化参数要求
    """
    try:
        result = NetworkAPISimulator.dns_resolve(request.domain)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ping/test")
async def ping_test(request: PingTestRequest):
    """
    Ping连通性测试 - 简化版
    
    输入参数：仅需target（目标地址）
    输出字段：3个核心字段
    - connectivity_status: 连通状态（reachable/partial/unreachable）
    - packet_loss_rate: 丢包率（0.0-1.0）
    - avg_rtt: 平均往返时间（毫秒，不可达时为null）
    
    完全符合设计文档的最小化参数要求
    """
    try:
        result = NetworkAPISimulator.ping_test(request.target)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/http/check")
async def http_check(request: HTTPCheckRequest):
    """
    HTTP服务检查 - 简化版
    
    输入参数：仅需url（目标URL）
    输出字段：4个核心字段
    - http_status_code: HTTP状态码（0表示连接失败）
    - availability: 可用性状态（available/degraded/unavailable/unreachable）
    - response_time: 响应时间（毫秒，不可达时为null）
    - error_message: 错误信息（无错误时为null）
    
    完全符合设计文档的最小化参数要求
    """
    try:
        result = NetworkAPISimulator.http_check(request.url)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 批量测试接口（可选） ====================

@app.post("/api/batch/network-test")
async def batch_network_test(
    domains: List[str] = Body(..., description="DNS解析域名列表"),
    targets: List[str] = Body(..., description="Ping测试目标列表"),
    urls: List[str] = Body(..., description="HTTP检查URL列表")
):
    """
    批量网络测试接口
    
    支持一次性执行多个网络测试任务
    用于复杂诊断场景的并行测试
    """
    results = {
        "dns_results": [],
        "ping_results": [],
        "http_results": [],
        "timestamp": datetime.now().isoformat()
    }
    
    # DNS解析测试
    for domain in domains[:10]:  # 限制最多10个
        result = NetworkAPISimulator.dns_resolve(domain)
        result["domain"] = domain
        results["dns_results"].append(result)
    
    # Ping连通性测试
    for target in targets[:10]:  # 限制最多10个
        result = NetworkAPISimulator.ping_test(target)
        result["target"] = target
        results["ping_results"].append(result)
    
    # HTTP可用性测试
    for url in urls[:10]:  # 限制最多10个
        result = NetworkAPISimulator.http_check(url)
        result["url"] = url
        results["http_results"].append(result)
    
    return results

# ==================== 启动配置 ====================

if __name__ == "__main__":
    print("🚀 启动简化版网管API系统...")
    print("=" * 60)
    print("📋 服务信息:")
    print("   地址: http://localhost:9000")
    print("   文档: http://localhost:9000/docs")
    print("   版本: 2.0.0")
    print("")
    print("🎯 设计特点:")
    print("   ✅ 最小参数设计（每接口1个核心参数）")
    print("   ✅ 标准响应格式（3-4个核心字段）") 
    print("   ✅ 语义化字段命名")
    print("   ✅ 与知识库驱动系统完全对齐")
    print("")
    print("📡 简化接口:")
    print("   POST /api/dns/resolve   - DNS解析（domain → 4字段）")
    print("   POST /api/ping/test     - Ping测试（target → 3字段）")
    print("   POST /api/http/check    - HTTP检查（url → 4字段）")
    print("")
    print("📊 简化效果:")
    print("   DNS接口：15+字段 → 4字段（减少75%）")
    print("   Ping接口：15+字段 → 3字段（减少80%）")
    print("   HTTP接口：20+字段 → 4字段（减少80%）")
    print("=" * 60)
    print()
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9000,
        log_level="info"
    )