"""
异常处理中间件
统一的错误处理和响应格式化
"""

import time
import traceback
import logging
from typing import Callable, Dict, Any, Optional
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from pydantic import ValidationError

from app.core.logging import get_logger

logger = get_logger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """统一异常处理中间件"""
    
    def __init__(self, app, debug: bool = False):
        super().__init__(app)
        self.debug = debug
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求并捕获异常"""
        try:
            response = await call_next(request)
            return response
            
        except HTTPException as e:
            # FastAPI HTTP异常，直接传递
            return await self._handle_http_exception(request, e)
            
        except ValidationError as e:
            # Pydantic验证错误
            return await self._handle_validation_error(request, e)
            
        except SQLAlchemyError as e:
            # 数据库错误
            return await self._handle_database_error(request, e)
            
        except Exception as e:
            # 其他未捕获的异常
            return await self._handle_generic_error(request, e)
    
    async def _handle_http_exception(self, request: Request, exc: HTTPException) -> JSONResponse:
        """处理HTTP异常"""
        request_id = getattr(request.state, "request_id", "unknown")
        
        # 记录日志（4xx不记录为错误）
        if exc.status_code >= 500:
            logger.error(
                f"HTTP {exc.status_code} error",
                extra={
                    "request_id": request_id,
                    "url": str(request.url),
                    "method": request.method,
                    "status_code": exc.status_code,
                    "detail": exc.detail
                }
            )
        else:
            logger.warning(
                f"HTTP {exc.status_code} error",
                extra={
                    "request_id": request_id,
                    "url": str(request.url),
                    "method": request.method,
                    "status_code": exc.status_code,
                    "detail": exc.detail
                }
            )
        
        # 统一的错误响应格式
        error_response = {
            "code": exc.status_code,
            "message": exc.detail,
            "data": None,
            "timestamp": time.time(),
            "request_id": request_id
        }
        
        # 添加调试信息
        if self.debug and exc.status_code >= 500:
            error_response["debug"] = {
                "type": "HTTPException",
                "traceback": traceback.format_exc()
            }
        
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response,
            headers=getattr(exc, "headers", None)
        )
    
    async def _handle_validation_error(self, request: Request, exc: ValidationError) -> JSONResponse:
        """处理数据验证错误"""
        request_id = getattr(request.state, "request_id", "unknown")
        
        logger.warning(
            "Validation error",
            extra={
                "request_id": request_id,
                "url": str(request.url),
                "method": request.method,
                "errors": exc.errors()
            }
        )
        
        # 格式化验证错误
        formatted_errors = []
        for error in exc.errors():
            field = " -> ".join(str(loc) for loc in error["loc"])
            formatted_errors.append({
                "field": field,
                "message": error["msg"],
                "type": error["type"]
            })
        
        error_response = {
            "code": 422,
            "message": "数据验证失败",
            "data": {
                "validation_errors": formatted_errors
            },
            "timestamp": time.time(),
            "request_id": request_id
        }
        
        if self.debug:
            error_response["debug"] = {
                "type": "ValidationError",
                "raw_errors": exc.errors()
            }
        
        return JSONResponse(
            status_code=422,
            content=error_response
        )
    
    async def _handle_database_error(self, request: Request, exc: SQLAlchemyError) -> JSONResponse:
        """处理数据库错误"""
        request_id = getattr(request.state, "request_id", "unknown")
        
        logger.error(
            "Database error",
            extra={
                "request_id": request_id,
                "url": str(request.url),
                "method": request.method,
                "error": str(exc)
            },
            exc_info=True
        )
        
        # 区分不同类型的数据库错误
        if isinstance(exc, IntegrityError):
            message = "数据完整性错误，可能存在重复或关联约束冲突"
            status_code = 409
        else:
            message = "数据库操作失败"
            status_code = 500
        
        error_response = {
            "code": status_code,
            "message": message,
            "data": None,
            "timestamp": time.time(),
            "request_id": request_id
        }
        
        if self.debug:
            error_response["debug"] = {
                "type": "SQLAlchemyError",
                "error": str(exc),
                "traceback": traceback.format_exc()
            }
        
        return JSONResponse(
            status_code=status_code,
            content=error_response
        )
    
    async def _handle_generic_error(self, request: Request, exc: Exception) -> JSONResponse:
        """处理通用异常"""
        request_id = getattr(request.state, "request_id", "unknown")
        
        logger.error(
            "Unhandled exception",
            extra={
                "request_id": request_id,
                "url": str(request.url),
                "method": request.method,
                "error": str(exc),
                "type": type(exc).__name__
            },
            exc_info=True
        )
        
        error_response = {
            "code": 500,
            "message": "服务器内部错误",
            "data": None,
            "timestamp": time.time(),
            "request_id": request_id
        }
        
        if self.debug:
            error_response["debug"] = {
                "type": type(exc).__name__,
                "error": str(exc),
                "traceback": traceback.format_exc()
            }
        
        return JSONResponse(
            status_code=500,
            content=error_response
        )


class SecurityMiddleware(BaseHTTPMiddleware):
    """安全中间件"""
    
    def __init__(self, app):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """添加安全响应头"""
        response = await call_next(request)
        
        # 添加安全响应头
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": "default-src 'self'",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
        }
        
        for header, value in security_headers.items():
            response.headers[header] = value
        
        return response


class CORSMiddleware(BaseHTTPMiddleware):
    """自定义CORS中间件（如果需要更多控制）"""
    
    def __init__(
        self, 
        app,
        allow_origins: list = None,
        allow_methods: list = None,
        allow_headers: list = None,
        allow_credentials: bool = True
    ):
        super().__init__(app)
        self.allow_origins = allow_origins or ["*"]
        self.allow_methods = allow_methods or ["*"]
        self.allow_headers = allow_headers or ["*"]
        self.allow_credentials = allow_credentials
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理CORS"""
        origin = request.headers.get("origin")
        
        # 处理预检请求
        if request.method == "OPTIONS":
            response = Response()
            response.status_code = 200
        else:
            response = await call_next(request)
        
        # 添加CORS头
        if origin and (self.allow_origins == ["*"] or origin in self.allow_origins):
            response.headers["Access-Control-Allow-Origin"] = origin
        elif self.allow_origins == ["*"]:
            response.headers["Access-Control-Allow-Origin"] = "*"
        
        if self.allow_credentials:
            response.headers["Access-Control-Allow-Credentials"] = "true"
        
        response.headers["Access-Control-Allow-Methods"] = ", ".join(self.allow_methods)
        response.headers["Access-Control-Allow-Headers"] = ", ".join(self.allow_headers)
        
        return response


# 创建中间件实例
error_handler_middleware = ErrorHandlerMiddleware(app=None, debug=False)
security_middleware = SecurityMiddleware(app=None)