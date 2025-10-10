#!/usr/bin/env python3
"""
简化的后端启动脚本，专门用于测试知识库上传功能
"""

import sys
import os
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
backend_dir = project_root / "backend"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(backend_dir))

# 设置环境变量，启用知识库功能
os.environ.setdefault("PYTHONPATH", f"{str(project_root)};{str(backend_dir)}")
os.environ.pop("DISABLE_VECTOR_SERVICE", None)  # 确保向量服务可用

if __name__ == "__main__":
    try:
        # 切换到backend目录
        os.chdir(str(backend_dir))
        
        print("🚀 启动简化的后端服务...")
        print("📍 主要功能: 知识库文档上传")
        print("📍 访问地址:")
        print("   - API文档: http://localhost:8000/docs")
        print("   - 健康检查: http://localhost:8000/api/v1/health")
        print("   - 知识库上传: POST http://localhost:8000/api/v1/knowledge/documents/upload")
        
        import uvicorn
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # 禁用reload避免文件监听问题
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)