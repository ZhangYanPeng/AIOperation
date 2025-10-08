#!/usr/bin/env python3
"""
简化的后端启动脚本 - 避免依赖问题
"""

import sys
import os
from pathlib import Path

# 添加backend目录到Python路径
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# 设置环境变量
os.environ.setdefault("PYTHONPATH", str(backend_dir))

# 禁用向量服务来避免依赖问题
os.environ["DISABLE_VECTOR_SERVICE"] = "true"

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 启动运维智能诊断系统后端(简化版)...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8002")
    print("   - API文档: http://localhost:8002/docs") 
    print("   - 健康检查: http://localhost:8002/health")
    print("⚠️  注意: 向量服务已禁用")
    
    try:
        uvicorn.run(
            "app.main_simple:app",
            host="0.0.0.0",
            port=8002,
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)