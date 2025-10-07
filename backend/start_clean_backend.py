#!/usr/bin/env python3
"""
清洁的后端应用启动脚本 - 避免模块冲突
"""
import sys
import os
from pathlib import Path

# 确保只添加 backend 目录到路径，避免冲突
backend_dir = Path(__file__).parent
project_root = backend_dir.parent

# 清理 sys.path，移除可能冲突的路径
sys.path = [p for p in sys.path if str(project_root) not in p]

# 只添加 backend 目录
sys.path.insert(0, str(backend_dir))

# 设置环境变量
os.environ.setdefault("PYTHONPATH", str(backend_dir))

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 启动清洁的后端应用...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8001")
    print("   - API文档: http://localhost:8001/docs") 
    print("   - 健康检查: http://localhost:8001/health")
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8001,  # 使用不同端口避免冲突
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)