"""
性能监控中间件
收集API性能指标，支持Prometheus集成
"""

import time
import asyncio
from typing import Dict, Optional, Callable
from collections import defaultdict, deque
from dataclasses import dataclass, field
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class MetricEntry:
    """性能指标条目"""
    timestamp: float
    duration: float
    status_code: int
    method: str
    path: str
    client_ip: str


class MetricsCollector:
    """性能指标收集器"""
    
    def __init__(self, max_entries: int = 10000):
        self.max_entries = max_entries
        self.metrics: deque = deque(maxlen=max_entries)
        self.counters: Dict[str, int] = defaultdict(int)
        self.timers: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._lock = asyncio.Lock()
    
    async def record_request(self, entry: MetricEntry):
        """记录请求指标"""
        async with self._lock:
            self.metrics.append(entry)
            
            # 更新计数器
            self.counters[f"requests_total"] += 1
            self.counters[f"requests_{entry.method.lower()}_total"] += 1
            self.counters[f"responses_{entry.status_code}_total"] += 1
            
            # 记录响应时间
            path_key = self._normalize_path(entry.path)
            self.timers[f"request_duration_{path_key}"].append(entry.duration)
            self.timers["request_duration_all"].append(entry.duration)
    
    def _normalize_path(self, path: str) -> str:
        """标准化路径用于指标标签"""
        # 移除查询参数
        if "?" in path:
            path = path.split("?")[0]
        
        # 替换路径参数
        path_parts = path.split("/")
        normalized_parts = []
        
        for part in path_parts:
            if part and (part.isdigit() or len(part) == 36):  # UUID or ID
                normalized_parts.append("{id}")
            else:
                normalized_parts.append(part)
        
        return "_".join(filter(None, normalized_parts)).replace("-", "_")
    
    async def get_metrics_summary(self) -> Dict:
        """获取指标摘要"""
        async with self._lock:
            current_time = time.time()
            recent_metrics = [
                m for m in self.metrics 
                if current_time - m.timestamp < 300  # 最近5分钟
            ]
            
            if not recent_metrics:
                return {"status": "no_data"}
            
            # 计算统计信息
            durations = [m.duration for m in recent_metrics]
            status_codes = [m.status_code for m in recent_metrics]
            
            summary = {
                "total_requests": len(recent_metrics),
                "avg_response_time": sum(durations) / len(durations),
                "min_response_time": min(durations),
                "max_response_time": max(durations),
                "error_rate": len([s for s in status_codes if s >= 400]) / len(status_codes),
                "success_rate": len([s for s in status_codes if 200 <= s < 400]) / len(status_codes),
                "requests_per_minute": len(recent_metrics) / 5,  # 5分钟窗口
            }
            
            # 添加响应时间分位数
            sorted_durations = sorted(durations)
            n = len(sorted_durations)
            if n > 0:
                summary.update({
                    "p50_response_time": sorted_durations[int(n * 0.5)],
                    "p90_response_time": sorted_durations[int(n * 0.9)],
                    "p95_response_time": sorted_durations[int(n * 0.95)],
                    "p99_response_time": sorted_durations[int(n * 0.99)],
                })
            
            return summary
    
    async def get_prometheus_metrics(self) -> str:
        """生成Prometheus格式的指标"""
        async with self._lock:
            lines = []
            
            # 计数器指标
            for name, value in self.counters.items():
                lines.append(f'# TYPE {name} counter')
                lines.append(f'{name} {value}')
            
            # 响应时间指标
            for name, durations in self.timers.items():
                if durations:
                    avg_duration = sum(durations) / len(durations)
                    lines.append(f'# TYPE {name}_avg gauge')
                    lines.append(f'{name}_avg {avg_duration:.6f}')
            
            return '\n'.join(lines)


class MetricsMiddleware(BaseHTTPMiddleware):
    """性能指标中间件"""
    
    def __init__(self, app, collector: Optional[MetricsCollector] = None):
        super().__init__(app)
        self.collector = collector or MetricsCollector()
        self.skip_paths = {"/health", "/metrics", "/docs", "/redoc", "/openapi.json"}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求并收集指标"""
        # 跳过某些路径
        if request.url.path in self.skip_paths:
            return await call_next(request)
        
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # 记录指标
            entry = MetricEntry(
                timestamp=start_time,
                duration=duration,
                status_code=response.status_code,
                method=request.method,
                path=request.url.path,
                client_ip=self._get_client_ip(request)
            )
            
            await self.collector.record_request(entry)
            
            # 添加响应头
            response.headers["X-Response-Time"] = f"{duration:.6f}"
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            
            # 记录错误指标
            entry = MetricEntry(
                timestamp=start_time,
                duration=duration,
                status_code=500,
                method=request.method,
                path=request.url.path,
                client_ip=self._get_client_ip(request)
            )
            
            await self.collector.record_request(entry)
            
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"


class HealthCheckMiddleware(BaseHTTPMiddleware):
    """健康检查中间件"""
    
    def __init__(self, app, collector: Optional[MetricsCollector] = None):
        super().__init__(app)
        self.collector = collector or MetricsCollector()
        self.start_time = time.time()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理健康检查增强信息"""
        if request.url.path == "/health/detailed":
            return await self._detailed_health_check(request)
        elif request.url.path == "/metrics":
            return await self._prometheus_metrics(request)
        else:
            return await call_next(request)
    
    async def _detailed_health_check(self, request: Request) -> Response:
        """详细健康检查"""
        try:
            # 获取系统指标
            metrics_summary = await self.collector.get_metrics_summary()
            
            # 检查关键服务
            health_data = {
                "status": "healthy",
                "timestamp": time.time(),
                "uptime_seconds": time.time() - self.start_time,
                "version": "1.0.0",
                "metrics": metrics_summary,
                "services": await self._check_services()
            }
            
            return Response(
                content=str(health_data),
                media_type="application/json",
                status_code=200
            )
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return Response(
                content='{"status": "unhealthy", "error": "' + str(e) + '"}',
                media_type="application/json",
                status_code=503
            )
    
    async def _prometheus_metrics(self, request: Request) -> Response:
        """Prometheus指标端点"""
        try:
            metrics_text = await self.collector.get_prometheus_metrics()
            return Response(
                content=metrics_text,
                media_type="text/plain",
                status_code=200
            )
        except Exception as e:
            logger.error(f"Metrics generation failed: {e}")
            return Response(
                content="# Metrics unavailable\n",
                media_type="text/plain",
                status_code=503
            )
    
    async def _check_services(self) -> Dict:
        """检查外部服务状态"""
        services = {}
        
        try:
            # 检查数据库
            from app.models.database.connection import get_db_session
            async with get_db_session() as session:
                await session.execute("SELECT 1")
            services["database"] = {"status": "healthy", "type": "postgresql"}
        except Exception as e:
            services["database"] = {"status": "unhealthy", "error": str(e)}
        
        try:
            # 检查Redis
            from app.services.cache.redis_client import get_redis
            redis = get_redis()
            await redis.ping()
            services["redis"] = {"status": "healthy", "type": "redis"}
        except Exception as e:
            services["redis"] = {"status": "unhealthy", "error": str(e)}
        
        try:
            # 检查Ollama
            from app.services.llm.ollama_client import get_ollama_client
            ollama = await get_ollama_client()
            health = await ollama.health_check()
            services["ollama"] = {
                "status": "healthy" if health else "unhealthy",
                "type": "llm_service"
            }
        except Exception as e:
            services["ollama"] = {"status": "unhealthy", "error": str(e)}
        
        return services


# 全局指标收集器
_metrics_collector = MetricsCollector()

# 创建中间件实例
metrics_middleware = MetricsMiddleware(app=None, collector=_metrics_collector)
health_check_middleware = HealthCheckMiddleware(app=None, collector=_metrics_collector)


def get_metrics_collector() -> MetricsCollector:
    """获取全局指标收集器"""
    return _metrics_collector