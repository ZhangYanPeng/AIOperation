"""
简化版后端应用 - 用于测试逐步诊断功能
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# 设置环境变量
os.environ["DISABLE_VECTOR_SERVICE"] = "true"

from app.core.logging import get_logger

# 简化版，不依赖数据库

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("应用启动中...")
    
    # 简化版，不初始化数据库
    logger.info("简化版初始化完成")
    
    yield
    
    # 清理资源
    logger.info("应用关闭中...")


# 创建FastAPI应用
app = FastAPI(
    title="运维智能诊断系统 API",
    description="基于大模型的运维故障诊断系统（简化版）",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境，生产环境应指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 基本健康检查
@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "message": "简化版后端运行正常"}

@app.get("/")
async def root():
    """根路径"""
    return {"message": "运维智能诊断系统 API（简化版）", "docs_url": "/docs"}

# 导入API路由 - 只导入必要的部分
try:
    from app.api.v1.auth import router as auth_router
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["认证"])
    logger.info("认证路由加载成功")
except Exception as e:
    logger.error("认证路由加载失败", error=str(e))

try:
    from app.api.v1.diagnosis import router as diagnosis_router
    app.include_router(diagnosis_router, prefix="/api/v1/diagnosis", tags=["诊断"])
    logger.info("诊断路由加载成功")
except Exception as e:
    logger.error("诊断路由加载失败", error=str(e))

# 添加知识库路由
try:
    import sys
    import os
    # 添加上级目录到路径
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
    from api.knowledge import router as knowledge_router
    app.include_router(knowledge_router, prefix="/api/v1", tags=["知识库"])
    logger.info("知识库路由加载成功")
except Exception as e:
    logger.error("知识库路由加载失败", error=str(e))

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error("未处理的异常", error=str(exc), path=str(request.url))
    return JSONResponse(
        status_code=500,
        content={"detail": f"内部服务器错误: {str(exc)}"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)