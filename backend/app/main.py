"""
FastAPI 主应用
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import time
import uuid
from app.core.config import settings
from app.core.logging import get_logger, log_api_request
from app.models.database import init_db, close_db
from app.services.cache.redis_client import init_redis, close_redis
from app.services.queue.kafka_client import init_kafka, close_kafka
from app.api.v1 import api_router
from app.api.websocket.diagnosis import router as ws_router
from app.middleware import (
    logging_middleware, access_log_middleware,
    rate_limit_middleware, error_handler_middleware,
    security_middleware, metrics_middleware, health_check_middleware
)

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("Starting AI Operation System...")
    
    # ⚠️ 禁用数据库初始化，系统使用 Elasticsearch 作为主存储
    # await init_db()
    logger.info("⚠️ 跳过 PostgreSQL/SQLite 数据库初始化，使用 Elasticsearch 作为主存储")
    
    # 初始化Redis
    # await init_redis()
    logger.info("⚠️ 跳过 Redis 初始化")
    
    # 初始化Kafka
    # if settings.kafka:
    #     await init_kafka()
    logger.info("⚠️ 跳过 Kafka 初始化")
    
    logger.info("AI Operation System started successfully")
    
    yield
    
    # 关闭时执行
    logger.info("Shutting down AI Operation System...")
    
    # 关闭数据库连接
    # await close_db()
    
    # 关闭Redis连接
    # await close_redis()
    
    # 关闭Kafka连接
    # if settings.kafka:
    #     await close_kafka()
    
    logger.info("AI Operation System shutdown complete")


def create_app() -> FastAPI:
    """创建FastAPI应用实例"""
    
    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )
    
    # 添加中间件
    setup_middleware(app)
    
    # 添加路由
    setup_routes(app)
    
    # 添加异常处理
    setup_exception_handlers(app)
    
    return app


def setup_middleware(app: FastAPI) -> None:
    """设置中间件"""
    
    # CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # ⚠️ 临时禁用所有其他中间件，排查问题
    # # 信任主机中间件
    # if not settings.debug:
    #     app.add_middleware(
    #         TrustedHostMiddleware,
    #         allowed_hosts=["localhost", "127.0.0.1", "*.aioperation.com"]
    #     )
    # 
    # # 添加新的性能监控中间件
    # app.add_middleware(metrics_middleware.__class__, collector=metrics_middleware.collector)
    # # ⚠️ 禁用 HealthCheckMiddleware（它会尝试检查 Redis 和数据库）
    # # app.add_middleware(health_check_middleware.__class__, collector=health_check_middleware.collector)
    # 
    # # 添加限流中间件
    # # ⚠️ 禁用限流中间件（需要 Redis）
    # # if settings.security.rate_limit_enabled:
    # #     app.add_middleware(rate_limit_middleware.__class__)
    # 
    # # 添加日志中间件
    # app.add_middleware(logging_middleware.__class__)
    # 
    # # 添加安全中间件
    # app.add_middleware(security_middleware.__class__)
    # 
    # # 添加错误处理中间件
    # app.add_middleware(error_handler_middleware.__class__)
    
    # 请求日志中间件
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """记录API请求日志"""
        # 生成请求ID
        request_id = str(uuid.uuid4())
        
        # 记录开始时间
        start_time = time.time()
        
        # 处理请求
        response = await call_next(request)
        
        # 计算处理时间
        duration_ms = (time.time() - start_time) * 1000
        
        # 记录请求日志
        log_api_request(
            method=request.method,
            url=str(request.url),
            status_code=response.status_code,
            duration_ms=duration_ms,
            request_id=request_id,
            user_agent=request.headers.get("user-agent"),
            client_ip=request.client.host if request.client else None,
        )
        
        # 添加响应头
        response.headers["X-Request-ID"] = request_id
        
        return response


def setup_routes(app: FastAPI) -> None:
    """设置路由"""
    
    # 健康检查
    @app.get("/health")
    async def health_check():
        """健康检查端点"""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
            "timestamp": time.time()
        }
    
    # API健康检查 (在API路由下)
    @app.get("/api/v1/health")
    async def api_health_check():
        """API健康检查端点"""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
            "timestamp": time.time()
        }
    
    # API路由
    app.include_router(api_router, prefix=settings.api.v1_prefix)
    
    # WebSocket路由
    app.include_router(ws_router, prefix="/api/v1/ws", tags=["WebSocket"])


def setup_exception_handlers(app: FastAPI) -> None:
    """设置异常处理器"""
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """全局异常处理器"""
        logger.error(
            "Unhandled exception",
            exc_info=exc,
            url=str(request.url),
            method=request.method,
        )
        
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "message": "Internal server error",
                "data": None,
                "timestamp": time.time(),
                "request_id": getattr(request.state, "request_id", None),
            }
        )


# 创建应用实例
app = create_app()