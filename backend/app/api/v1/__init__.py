"""
API v1 路由配置
"""
import os
from fastapi import APIRouter
# from app.api.v1.auth import router as auth_router  # 已移除认证
from app.api.v1.diagnosis import router as diagnosis_router
from app.api.v1.diagnosis_stream import router as diagnosis_stream_router
from app.api.v1.execution import router as execution_router
from app.api.v1.classification import router as classification_router
# 条件性导入知识库模块，避免依赖问题
if not os.getenv("DISABLE_VECTOR_SERVICE", "false").lower() == "true":
    from app.api.v1.knowledge import router as knowledge_router
    from app.api.v1.agent_knowledge_search import router as agent_search_router
    from app.api.v1.document_category_management import router as category_mgmt_router
    from app.api.v1.processing_rules_management import router as rules_mgmt_router
else:
    knowledge_router = None
    agent_search_router = None
    category_mgmt_router = None
    rules_mgmt_router = None
from app.api.v1.admin import router as admin_router
from app.api.v1.queue import router as queue_router
from app.api.v1.test_logs import router as test_logs_router

api_router = APIRouter()

# 注册各模块路由
# api_router.include_router(auth_router, prefix="/auth", tags=["认证"])  # 已移除认证
api_router.include_router(classification_router, prefix="/classification", tags=["问题分类"])
api_router.include_router(diagnosis_router, prefix="/diagnosis", tags=["诊断"])
api_router.include_router(diagnosis_stream_router, prefix="/diagnosis", tags=["流式诊断"])
api_router.include_router(execution_router, prefix="/execution", tags=["执行"])
if knowledge_router is not None:
    api_router.include_router(knowledge_router, prefix="/knowledge", tags=["知识库"])
if agent_search_router is not None:
    api_router.include_router(agent_search_router, prefix="/agent-knowledge", tags=["智能体知识搜索"])
if category_mgmt_router is not None:
    api_router.include_router(category_mgmt_router, prefix="/category-management", tags=["分类管理"])
if rules_mgmt_router is not None:
    api_router.include_router(rules_mgmt_router, prefix="/rules-management", tags=["规则管理"])
api_router.include_router(admin_router, prefix="/admin", tags=["管理"])
api_router.include_router(queue_router, prefix="/queue", tags=["消息队列"])
api_router.include_router(test_logs_router, prefix="/test", tags=["测试日志"])

__all__ = ["api_router"]