# 简化版主应用入口，避免依赖问题
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from fastapi import FastAPI, Request
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    import uvicorn
except ImportError as e:
    print(f"❌ 缺少依赖: {e}")
    print("💡 请先安装依赖: pip install -r requirements.txt")
    sys.exit(1)

# 创建 FastAPI 应用
app = FastAPI(
    title="运维智能诊断系统",
    version="1.0.0",
    description="基于 AgentScope 的智能运维诊断系统",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 导入健康检查函数
from api.health import create_health_router
health_funcs = create_health_router()

# 注册基础路由
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "欢迎使用运维智能诊断系统",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }

@app.get("/api/v1/health")
async def health_endpoint():
    """健康检查接口"""
    try:
        result = await health_funcs["health_check"]()
        return result
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "message": "健康检查失败"
            }
        )

@app.get("/api/v1/health/simple")
async def simple_health_endpoint():
    """简单健康检查"""
    return await health_funcs["simple_health_check"]()

# 尝试注册其他路由（如果依赖可用）
try:
    from api.auth import router as auth_router
    from api.diagnosis import router as diagnosis_router
    # from api.streaming import router as streaming_router  # 移除旧的流式接口，避免冲突
    from api.websocket import router as websocket_router
    from api.knowledge import router as knowledge_router
    
    # 注册认证路由（最重要）
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["认证"])
    
    # 注册其他路由
    app.include_router(diagnosis_router, prefix="/api/v1", tags=["诊断服务"])
<<<<<<< HEAD
    # app.include_router(streaming_router, prefix="/api/v1", tags=["流式接口"])  # 移除旧的流式接口
=======
    app.include_router(streaming_router, prefix="/api/v1", tags=["流式接口"])
>>>>>>> f940991654d19faf55063af75fb704a4278907c8
    app.include_router(websocket_router, prefix="/api/v1", tags=["WebSocket"])
    app.include_router(knowledge_router, prefix="/api/v1", tags=["知识库"])
    
    print("✅ 所有路由模块加载成功")
except ImportError as e:
    print(f"⚠️  部分路由模块加载失败: {e}")
    print("💡 尝试单独加载认证路由...")
    
    # 至少要保证认证路由可用
    try:
        from api.auth import router as auth_router
        app.include_router(auth_router, prefix="/api/v1/auth", tags=["认证"])
        print("✅ 认证路由加载成功")
    except ImportError as auth_e:
        print(f"❌ 认证路由加载失败: {auth_e}")
        print("💡 请检查api模块是否正确安装")

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    error_detail = {
        "error": "Internal Server Error",
        "message": str(exc),
        "path": str(request.url),
        "method": request.method
    }
    
    print(f"❌ 全局异常: {exc}")
    
    return JSONResponse(
        status_code=500,
        content=error_detail
    )

if __name__ == "__main__":
    print("🚀 启动运维智能诊断系统...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/api/v1/health")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )