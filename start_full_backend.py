#!/usr/bin/env python3
"""
启动完整后端服务脚本
"""

import sys
import os
from pathlib import Path

# 添加项目根目录和backend目录到Python路径
project_root = Path(__file__).parent
backend_dir = project_root / "backend"

sys.path.insert(0, str(project_root))
sys.path.insert(0, str(backend_dir))

# 设置环境变量
os.environ.setdefault("PYTHONPATH", f"{str(project_root)};{str(backend_dir)}")
os.environ.setdefault("DISABLE_VECTOR_SERVICE", "true")  # 禁用向量服务避免依赖问题

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 启动完整的运维智能诊断系统后端...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/api/v1/health")
    
    try:
        # 切换到backend目录
        os.chdir(str(backend_dir))
        
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)