"""
限流中间件
实现基于Redis的API限流功能
"""

import time
import logging
from typing import Dict, Any, Optional, Callable
from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.services.cache.redis_client import get_redis

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """API限流中间件"""
    
    def __init__(
        self,
        app,
        default_requests: int = 100,
        default_window: int = 60,
        redis_client=None
    ):
        super().__init__(app)
        self.default_requests = default_requests
        self.default_window = default_window
        self.redis_client = redis_client
        
        # 不同路径的限流配置（根据设计文档优化）
        self.rate_limits = {
            "/api/v1/auth/login": {"requests": 10, "window": 60},
            "/api/v1/auth/register": {"requests": 5, "window": 60},
            "/api/v1/diagnosis/stream": {"requests": 10, "window": 60},  # AI调用限流
            "/api/v1/execution/execute": {"requests": 30, "window": 60},
            "/api/v1/knowledge/search": {"requests": 50, "window": 60},
            "/api/v1/knowledge/documents": {"requests": 10, "window": 60},  # 文件上传限流
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""
        if not settings.security.rate_limit_enabled:
            return await call_next(request)
        
        try:
            # 获取客户端标识
            client_id = self._get_client_id(request)
            
            # 获取路径限制配置
            path = request.url.path
            rate_limit = self.rate_limits.get(path, {
                "requests": self.default_requests,
                "window": self.default_window
            })
            
            # 检查限流
            allowed, remaining, reset_time = await self._check_rate_limit(
                client_id, path, rate_limit["requests"], rate_limit["window"]
            )
            
            if not allowed:
                # 返回限流错误
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="请求过于频繁，请稍后再试",
                    headers={
                        "X-RateLimit-Limit": str(rate_limit["requests"]),
                        "X-RateLimit-Remaining": str(remaining),
                        "X-RateLimit-Reset": str(reset_time),
                        "Retry-After": str(reset_time - int(time.time()))
                    }
                )
            
            # 处理请求
            response = await call_next(request)
            
            # 添加限流响应头
            response.headers["X-RateLimit-Limit"] = str(rate_limit["requests"])
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_time)
            
            return response
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Rate limit middleware error: {e}")
            # 如果限流检查失败，允许请求继续
            return await call_next(request)
    
    def _get_client_id(self, request: Request) -> str:
        """获取客户端标识"""
        # 优先使用认证用户ID
        auth_header = request.headers.get("Authorization")
        if auth_header:
            # 这里应该解析JWT获取用户ID，简化处理
            try:
                from app.core.security import verify_token
                token = auth_header.replace("Bearer ", "")
                user_id = verify_token(token)
                if user_id:
                    return f"user:{user_id}"
            except:
                pass
        
        # 使用IP地址
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return f"ip:{forwarded_for.split(',')[0].strip()}"
        
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
    
    async def _check_rate_limit(
        self, 
        client_id: str, 
        path: str, 
        max_requests: int, 
        window_seconds: int
    ) -> tuple[bool, int, int]:
        """检查限流状态"""
        try:
            if not self.redis_client:
                self.redis_client = get_redis()
            
            current_time = int(time.time())
            window_start = current_time - window_seconds
            
            # Redis键
            key = f"rate_limit:{client_id}:{path}"
            
            # 使用sliding window算法
            pipe = self.redis_client.pipeline()
            
            # 清理过期的请求记录
            pipe.zremrangebyscore(key, 0, window_start)
            
            # 获取当前窗口内的请求数
            pipe.zcard(key)
            
            # 添加当前请求记录
            pipe.zadd(key, {str(current_time): current_time})
            
            # 设置过期时间
            pipe.expire(key, window_seconds + 1)
            
            results = await pipe.execute()
            
            current_requests = results[1]  # 清理后的请求数
            
            # 计算剩余请求数和重置时间
            remaining = max(0, max_requests - current_requests - 1)
            reset_time = current_time + window_seconds
            
            # 检查是否超过限制
            allowed = current_requests < max_requests
            
            return allowed, remaining, reset_time
            
        except Exception as e:
            logger.error(f"Rate limit check error: {e}")
            # 如果检查失败，允许请求
            return True, max_requests, int(time.time()) + window_seconds
    
    async def get_rate_limit_status(self, client_id: str, path: str) -> Dict[str, Any]:
        """获取限流状态"""
        try:
            rate_limit = self.rate_limits.get(path, {
                "requests": self.default_requests,
                "window": self.default_window
            })
            
            allowed, remaining, reset_time = await self._check_rate_limit(
                client_id, path, rate_limit["requests"], rate_limit["window"]
            )
            
            return {
                "allowed": allowed,
                "limit": rate_limit["requests"],
                "remaining": remaining,
                "reset_time": reset_time,
                "window_seconds": rate_limit["window"]
            }
            
        except Exception as e:
            logger.error(f"Get rate limit status error: {e}")
            return {
                "allowed": True,
                "limit": self.default_requests,
                "remaining": self.default_requests,
                "reset_time": int(time.time()) + self.default_window,
                "window_seconds": self.default_window
            }


# 创建限流中间件实例
rate_limit_middleware = RateLimitMiddleware(
    app=None,  # 将在main.py中设置
    default_requests=settings.security.rate_limit_requests,
    default_window=settings.security.rate_limit_window
)