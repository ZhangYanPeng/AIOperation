#!/usr/bin/env python3
"""
后端应用启动脚本
"""

import sys
import os
from pathlib import Path

# 强制无缓冲输出
os.environ['PYTHONUNBUFFERED'] = '1'
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, 'reconfigure') else None

# 添加backend目录到Python路径
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# 设置环境变量
os.environ.setdefault("PYTHONPATH", str(backend_dir))

if __name__ == "__main__":
    import uvicorn
    
    print("="*80)
    print("🚀 启动运维智能诊断系统后端...")
    print("="*80)
    print()
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs") 
    print("   - 健康检查: http://localhost:8000/health")
    print()
    print("🔍 日志输出: 直接显示在控制台")
    print("="*80)
    print()
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
            use_colors=True,  # 启用彩色输出
            access_log=True   # 启用访问日志
        )
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)