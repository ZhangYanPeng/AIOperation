#!/usr/bin/env python3
"""
AI运维诊断系统统一启动脚本
启动8000端口的统一后端服务
"""
import subprocess
import sys
import os
import signal
import time
from pathlib import Path

def check_python():
    """检查Python版本"""
    if sys.version_info < (3, 8):
        print("❌ 需要Python 3.8或更高版本")
        sys.exit(1)
    print(f"✅ Python版本: {sys.version}")

def check_dependencies():
    """检查依赖包"""
    try:
        import fastapi
        import uvicorn
        import requests
        import sqlite3
        print("✅ 依赖包检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖包: {e}")
        print("💡 请安装依赖: pip install -r requirements.txt")
        sys.exit(1)

def start_backend():
    """启动统一后端服务"""
    print("🚀 启动AI运维诊断系统统一后端服务...")
    print("📍 服务端口: 8000")
    print("📍 服务文件: enhanced_api_server_v2.py")
    
    try:
        # 启动增强版API服务器
        process = subprocess.Popen([
            sys.executable, "enhanced_api_server_v2.py"
        ], cwd=Path(__file__).parent)
        
        print(f"✅ 后端服务已启动 (PID: {process.pid})")
        print("📍 访问地址:")
        print("   - 主页: http://localhost:8000")
        print("   - API文档: http://localhost:8000/docs")
        print("   - 健康检查: http://localhost:8000/health")
        print("   - 知识库管理: http://localhost:8000/api/v1/knowledge/")
        print("   - 诊断会话: http://localhost:8000/api/v1/diagnosis/")
        
        # 等待服务启动
        print("⏳ 等待服务完全启动...")
        time.sleep(3)
        
        # 检查服务状态
        try:
            import requests
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("✅ 服务启动成功！")
            else:
                print(f"⚠️ 服务响应异常: {response.status_code}")
        except Exception:
            print("⚠️ 无法连接到服务，但进程已启动")
        
        print("\n💡 要停止服务，请按 Ctrl+C")
        
        # 等待用户中断
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n🛑 收到停止信号...")
            process.terminate()
            process.wait()
            print("✅ 服务已停止")
            
    except FileNotFoundError:
        print("❌ 找不到enhanced_api_server_v2.py文件")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

def main():
    """主函数"""
    print("🔧 AI运维诊断系统 - 统一后端启动器")
    print("=" * 50)
    
    # 检查环境
    check_python()
    check_dependencies()
    
    # 启动服务
    start_backend()

if __name__ == "__main__":
    main()