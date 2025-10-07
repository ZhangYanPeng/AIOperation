#!/usr/bin/env python3
"""
ReadTimeout修复配置补丁
应用到main.py以解决超时问题
"""

# 在main.py中添加这些配置
TIMEOUT_PATCHES = """
# 1. 在导入部分添加
import httpx
from app.core.config import settings

# 2. 在应用启动时配置全局超时
@app.on_event("startup")
async def configure_timeouts():
    \"\"\"配置全局超时设置\"\"\"
    # 更新Ollama客户端超时配置
    if hasattr(settings, 'ollama'):
        settings.ollama.timeout = 300
        settings.ollama.read_timeout = 600
        settings.ollama.connect_timeout = 30
    
    print("✅ 超时配置已应用，解决ReadTimeout问题")

# 3. 添加错误处理中间件
@app.middleware("http")
async def timeout_error_handler(request, call_next):
    \"\"\"处理超时错误\"\"\"
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        if 'ReadTimeout' in str(e) or 'timeout' in str(e).lower():
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=408,
                content={
                    "detail": "请求处理超时，请稍后重试",
                    "error_type": "timeout",
                    "message": "服务器正在处理复杂请求，请耐心等待"
                }
            )
        raise e
"""

if __name__ == "__main__":
    print("🔧 ReadTimeout修复配置")
    print("=" * 50)
    print(TIMEOUT_PATCHES)
    print("=" * 50)
    print("\n📋 应用步骤:")
    print("1. 将以上代码添加到 main.py")
    print("2. 重启后端服务")
    print("3. 前端已自动更新超时设置")
    print("4. 错误处理已改进")