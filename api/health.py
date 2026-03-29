# 简化版健康检查接口，避免依赖问题
import json
import urllib.request
import urllib.error
from datetime import datetime


def create_health_router():
    """创建健康检查路由（兼容版本）"""
    
    async def health_check():
        """系统健康检查"""
        health_status = {
            "status": "healthy",
            "version": "1.0.0",
            "components": {},
            "timestamp": datetime.now().isoformat()
        }
        
        # 检查 Ollama 大模型服务
        try:
            request = urllib.request.Request("http://localhost:11434/api/tags")
            with urllib.request.urlopen(request, timeout=5) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode())
                    models = data.get("models", [])
                    health_status["components"]["ollama"] = {
                        "status": "healthy",
                        "available_models": [m["name"] for m in models]
                    }
                else:
                    health_status["components"]["ollama"] = {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status}"
                    }
        except Exception as e:
            health_status["components"]["ollama"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # 检查 Elasticsearch
        try:
            request = urllib.request.Request("http://localhost:9200/_cluster/health")
            with urllib.request.urlopen(request, timeout=5) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode())
                    health_status["components"]["elasticsearch"] = {
                        "status": "healthy" if data["status"] in ["green", "yellow"] else "unhealthy",
                        "cluster_status": data["status"]
                    }
                else:
                    health_status["components"]["elasticsearch"] = {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status}"
                    }
        except Exception as e:
            health_status["components"]["elasticsearch"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # 检查 Chroma
        try:
            request = urllib.request.Request("http://localhost:8001/api/v1/heartbeat")
            with urllib.request.urlopen(request, timeout=5) as response:
                if response.status == 200:
                    health_status["components"]["chroma"] = {
                        "status": "healthy"
                    }
                else:
                    health_status["components"]["chroma"] = {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status}"
                    }
        except Exception as e:
            health_status["components"]["chroma"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # 计算整体状态
        unhealthy_components = [
            name for name, component in health_status["components"].items()
            if component["status"] != "healthy"
        ]
        
        if unhealthy_components:
            health_status["status"] = "degraded" if len(unhealthy_components) < len(health_status["components"]) else "unhealthy"
            health_status["unhealthy_components"] = unhealthy_components
        
        return health_status
    
    async def simple_health_check():
        """简单健康检查"""
        return {"status": "ok", "service": "diagnosis-system"}
    
    return {
        "health_check": health_check,
        "simple_health_check": simple_health_check
    }