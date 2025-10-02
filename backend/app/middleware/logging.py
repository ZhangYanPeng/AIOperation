"""
日志中间件
增强的请求日志记录和性能监控
"""

import time
import json
import uuid
import logging
from typing import Callable, Dict, Any, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """增强日志中间件"""
    
    def __init__(self, app, skip_paths: Optional[list] = None):
        super().__init__(app)
        self.skip_paths = skip_paths or ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求日志"""
        
        # 生成请求ID
        request_id = str(uuid.uuid4())
        
        # 跳过某些路径的详细日志
        if any(request.url.path.startswith(path) for path in self.skip_paths):
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            return response
        
        # 记录请求开始时间
        start_time = time.time()
        
        # 获取请求信息
        method = request.method
        url = str(request.url)
        path = request.url.path
        query_params = dict(request.query_params)
        headers = dict(request.headers)
        client_ip = self._get_client_ip(request)
        user_agent = headers.get("user-agent", "")
        
        # 获取请求体（仅对POST/PUT请求，且大小合理时）
        request_body = None
        if method in ["POST", "PUT", "PATCH"]:
            try:
                content_type = headers.get("content-type", "")
                if "application/json" in content_type:
                    body = await request.body()
                    if len(body) < 10000:  # 限制记录的请求体大小
                        request_body = json.loads(body.decode())
                        # 隐藏敏感信息
                        if isinstance(request_body, dict):
                            request_body = self._sanitize_data(request_body)
            except Exception as e:
                logger.debug(f"Failed to parse request body: {e}")
        
        # 记录请求开始
        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "query_params": query_params,
                "client_ip": client_ip,
                "user_agent": user_agent,
                "request_body": request_body
            }
        )
        
        # 设置请求ID到请求状态
        request.state.request_id = request_id
        
        try:
            # 处理请求
            response = await call_next(request)
            
            # 计算处理时间
            process_time = time.time() - start_time
            
            # 获取响应信息
            status_code = response.status_code
            response_headers = dict(response.headers)
            
            # 记录请求完成
            logger.info(
                "Request completed",
                extra={
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "status_code": status_code,
                    "process_time": process_time,
                    "client_ip": client_ip
                }
            )
            
            # 性能告警
            if process_time > 5.0:  # 超过5秒的请求
                logger.warning(
                    "Slow request detected",
                    extra={
                        "request_id": request_id,
                        "method": method,
                        "path": path,
                        "process_time": process_time,
                        "client_ip": client_ip
                    }
                )
            
            # 添加响应头
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            return response
            
        except Exception as e:
            # 计算处理时间
            process_time = time.time() - start_time
            
            # 记录异常
            logger.error(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "process_time": process_time,
                    "client_ip": client_ip,
                    "error": str(e)
                },
                exc_info=True
            )
            
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        # 检查X-Forwarded-For头（代理服务器）
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        # 检查X-Real-IP头（Nginx代理）
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # 使用客户端IP
        return request.client.host if request.client else "unknown"
    
    def _sanitize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清理敏感数据"""
        sensitive_fields = {
            "password", "passwd", "pwd", "secret", "token", "key", 
            "authorization", "auth", "credential", "access_token",
            "refresh_token", "api_key", "private_key"
        }
        
        sanitized = {}
        for key, value in data.items():
            if isinstance(key, str) and key.lower() in sensitive_fields:
                sanitized[key] = "***HIDDEN***"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_data(value)
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                sanitized[key] = [self._sanitize_data(item) for item in value]
            else:
                sanitized[key] = value
        
        return sanitized


class AccessLogMiddleware(BaseHTTPMiddleware):
    """访问日志中间件（类似Nginx访问日志）"""
    
    def __init__(self, app, log_format: str = "combined"):
        super().__init__(app)
        self.log_format = log_format
        self.access_logger = logging.getLogger("access")
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """记录访问日志"""
        start_time = time.time()
        
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # 格式化访问日志
            log_entry = self._format_log_entry(request, response, process_time)
            self.access_logger.info(log_entry)
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            # 记录错误访问日志
            log_entry = self._format_log_entry(request, None, process_time, error=str(e))
            self.access_logger.error(log_entry)
            
            raise
    
    def _format_log_entry(
        self, 
        request: Request, 
        response: Optional[Response], 
        process_time: float,
        error: Optional[str] = None
    ) -> str:
        """格式化日志条目"""
        client_ip = self._get_client_ip(request)
        method = request.method
        path = str(request.url)
        user_agent = request.headers.get("user-agent", "-")
        referer = request.headers.get("referer", "-")
        
        if response:
            status_code = response.status_code
            content_length = response.headers.get("content-length", "-")
        else:
            status_code = 500
            content_length = "-"
        
        if self.log_format == "combined":
            # Apache Combined Log Format
            return (
                f'{client_ip} - - [{time.strftime("%d/%b/%Y:%H:%M:%S %z")}] '
                f'"{method} {path} HTTP/1.1" {status_code} {content_length} '
                f'"{referer}" "{user_agent}" {process_time:.3f}s'
            )
        else:
            # 简化格式
            return (
                f'{client_ip} {method} {path} {status_code} '
                f'{process_time:.3f}s {error or ""}'
            )
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "-"


# 创建中间件实例
logging_middleware = LoggingMiddleware(app=None)
access_log_middleware = AccessLogMiddleware(app=None)