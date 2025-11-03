"""
简化版网管API服务
完全与知识库文档对齐的轻量级API实现

特点:
- 最小化参数(每个接口只需1个核心参数)
- 扁平化响应(移除嵌套结构)
- 与知识库文档完全对齐
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import random
from datetime import datetime

app = FastAPI(
    title="简化版网管API",
    description="与知识库驱动诊断系统完全对齐的轻量级网管接口",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 请求模型 ====================

class DNSRequest(BaseModel):
    """DNS解析请求 - 只需domain参数"""
    domain: str

class PingRequest(BaseModel):
    """Ping测试请求 - 只需target参数"""
    target: str

class HTTPRequest(BaseModel):
    """HTTP检查请求 - 只需url参数"""
    url: str

# ==================== 简化的数据生成器 ====================

class SimplifiedDataGenerator:
    """简化的智能数据生成器 - 只生成核心字段"""
    
    @staticmethod
    def dns_resolve(domain: str) -> dict:
        """
        DNS解析 - 简化版
        
        返回字段(与知识库完全对齐):
        - status: success/failed
        - domain: 请求的域名
        - resolved_ips: IP地址列表
        - primary_ip: 主要IP
        - response_time: 响应时间(毫秒)
        - error: 错误信息
        """
        # 模拟失败场景
        if "fail" in domain.lower() or "error" in domain.lower():
            return {
                "status": "failed",
                "domain": domain,
                "resolved_ips": [],
                "primary_ip": None,
                "response_time": None,
                "error": "DNS resolution failed: domain not found"
            }
        
        # 基于域名哈希生成一致的IP
        ip_suffix = hash(domain) % 200 + 34
        primary_ip = f"93.184.216.{ip_suffix}"
        secondary_ip = f"93.184.216.{ip_suffix + 1}"
        
        return {
            "status": "success",
            "domain": domain,
            "resolved_ips": [primary_ip, secondary_ip],
            "primary_ip": primary_ip,
            "response_time": random.randint(20, 100),
            "error": None
        }
    
    @staticmethod
    def ping_test(target: str) -> dict:
        """
        Ping测试 - 简化版
        
        返回字段(与知识库完全对齐):
        - status: success/failed
        - target: 测试目标
        - connectivity: fully_reachable/partially_reachable/unreachable
        - packet_loss_rate: 丢包率(0.0-1.0)
        - avg_rtt: 平均往返时间(毫秒), null表示不可达
        - error: 错误信息
        """
        # 模拟不同的网络状况
        if target.endswith(".100") or "fail" in target.lower():
            # 完全不可达
            return {
                "status": "success",
                "target": target,
                "connectivity": "unreachable",
                "packet_loss_rate": 1.0,
                "avg_rtt": None,
                "error": None
            }
        elif target.endswith(".200"):
            # 部分可达(连通性差)
            return {
                "status": "success",
                "target": target,
                "connectivity": "partially_reachable",
                "packet_loss_rate": random.uniform(0.5, 0.8),
                "avg_rtt": random.uniform(200, 500),
                "error": None
            }
        else:
            # 完全可达
            loss_rate = random.uniform(0.0, 0.05)
            return {
                "status": "success",
                "target": target,
                "connectivity": "fully_reachable",
                "packet_loss_rate": round(loss_rate, 3),
                "avg_rtt": round(random.uniform(10, 50), 2),
                "error": None
            }
    
    @staticmethod
    def http_check(url: str) -> dict:
        """
        HTTP检查 - 简化版
        
        返回字段(与知识库完全对齐):
        - status: success/failed
        - url: 检查的URL
        - http_status_code: HTTP状态码(0表示连接失败)
        - availability: available/degraded/unreachable
        - response_time: 响应时间(毫秒), null表示不可达
        - error: 错误信息
        """
        # 模拟各种HTTP状态
        if "error" in url.lower() or "fail" in url.lower():
            # 连接失败
            return {
                "status": "success",
                "url": url,
                "http_status_code": 0,
                "availability": "unreachable",
                "response_time": None,
                "error": "Connection timeout"
            }
        elif "slow" in url.lower():
            # 响应慢(降级)
            return {
                "status": "success",
                "url": url,
                "http_status_code": 200,
                "availability": "degraded",
                "response_time": random.randint(8000, 15000),
                "error": None
            }
        elif "404" in url or "notfound" in url.lower():
            # 页面不存在
            return {
                "status": "success",
                "url": url,
                "http_status_code": 404,
                "availability": "unreachable",
                "response_time": random.randint(100, 500),
                "error": "Page not found"
            }
        elif "500" in url or "servererror" in url.lower():
            # 服务器错误
            return {
                "status": "success",
                "url": url,
                "http_status_code": 500,
                "availability": "unreachable",
                "response_time": random.randint(100, 500),
                "error": "Internal server error"
            }
        else:
            # 正常访问
            return {
                "status": "success",
                "url": url,
                "http_status_code": 200,
                "availability": "available",
                "response_time": random.randint(200, 1000),
                "error": None
            }

# ==================== API路由 ====================

@app.get("/")
async def root():
    """API信息"""
    return {
        "service": "简化版网管API",
        "version": "1.0.0",
        "status": "running",
        "features": [
            "与知识库完全对齐",
            "最小化参数设计",
            "扁平化响应结构",
            "一致性数据生成"
        ],
        "endpoints": {
            "dns_resolve": "POST /dns/resolve",
            "ping_test": "POST /ping/test",
            "http_check": "POST /http/check"
        }
    }

@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/dns/resolve")
async def dns_resolve(request: DNSRequest):
    """
    DNS域名解析
    
    简化版接口 - 只需domain参数
    返回字段与knowledge_base/parsing/api_parsing_dns.md完全对齐
    """
    return SimplifiedDataGenerator.dns_resolve(request.domain)

@app.post("/ping/test")
async def ping_test(request: PingRequest):
    """
    Ping连通性测试
    
    简化版接口 - 只需target参数
    返回字段与knowledge_base/parsing/api_parsing_ping.md完全对齐
    """
    return SimplifiedDataGenerator.ping_test(request.target)

@app.post("/http/check")
async def http_check(request: HTTPRequest):
    """
    HTTP服务可用性检查
    
    简化版接口 - 只需url参数
    返回字段与knowledge_base/parsing/api_parsing_http.md完全对齐
    """
    return SimplifiedDataGenerator.http_check(request.url)

# ==================== 兼容旧接口(可选) ====================

@app.post("/api/v1/dns/resolve")
async def dns_resolve_legacy(request: DNSRequest):
    """DNS解析 - 兼容旧路径"""
    return SimplifiedDataGenerator.dns_resolve(request.domain)

@app.post("/api/v1/connectivity/ping")
async def ping_test_legacy(request: PingRequest):
    """Ping测试 - 兼容旧路径"""
    return SimplifiedDataGenerator.ping_test(request.target)

@app.post("/api/v1/connectivity/http-check")
async def http_check_legacy(request: HTTPRequest):
    """HTTP检查 - 兼容旧路径"""
    return SimplifiedDataGenerator.http_check(request.url)

# ==================== 启动服务 ====================

if __name__ == "__main__":
    print("🚀 启动简化版网管API服务...")
    print("📋 服务地址: http://localhost:9000")
    print("📖 API文档: http://localhost:9000/docs")
    print("\n核心接口:")
    print("  POST /dns/resolve - DNS解析(只需domain)")
    print("  POST /ping/test - Ping测试(只需target)")
    print("  POST /http/check - HTTP检查(只需url)")
    print("\n✅ 所有接口均与知识库文档完全对齐\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9000,
        log_level="info"
    )
