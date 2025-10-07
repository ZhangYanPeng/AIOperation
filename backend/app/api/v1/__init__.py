"""
API v1 路由配置
"""
from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.diagnosis import router as diagnosis_router
from app.api.v1.execution import router as execution_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.admin import router as admin_router
from app.api.v1.queue import router as queue_router
from app.api.v1.test_logs import router as test_logs_router

api_router = APIRouter()

# 注册各模块路由
api_router.include_router(auth_router, prefix="/auth", tags=["认证"])
api_router.include_router(diagnosis_router, prefix="/diagnosis", tags=["诊断"])
api_router.include_router(execution_router, prefix="/execution", tags=["执行"])
api_router.include_router(knowledge_router, prefix="/knowledge", tags=["知识库"])
api_router.include_router(admin_router, prefix="/admin", tags=["管理"])
api_router.include_router(queue_router, prefix="/queue", tags=["消息队列"])
api_router.include_router(test_logs_router, prefix="/test", tags=["测试日志"])

__all__ = ["api_router"]