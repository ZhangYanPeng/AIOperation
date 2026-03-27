#!/usr/bin/env python3
"""
启动正式的运维智能诊断系统
使用backend/app/main.py作为主程序
"""

import sys
import os
import subprocess
from pathlib import Path

def check_database():
    """检查数据库是否已初始化"""
    print("📊 检查数据库状态...")
    try:
        result = subprocess.run([
            "docker", "exec", "aioperation-postgres-1", 
            "psql", "-U", "user", "-d", "diagnosis", 
            "-c", "SELECT COUNT(*) FROM users;"
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ 数据库已初始化")
            return True
        else:
            print("❌ 数据库未初始化")
            return False
    except Exception as e:
        print(f"❌ 数据库检查失败: {e}")
        return False

def init_database():
    """初始化数据库"""
    print("🔧 正在初始化数据库...")
    try:
        # 复制SQL文件到容器
        subprocess.run([
            "docker", "cp", "init_db_complete.sql", 
            "aioperation-postgres-1:/tmp/init_db_complete.sql"
        ], check=True)
        
        # 执行初始化脚本
        subprocess.run([
            "docker", "exec", "aioperation-postgres-1",
            "psql", "-U", "user", "-d", "diagnosis",
            "-f", "/tmp/init_db_complete.sql"
        ], check=True)
        
        print("✅ 数据库初始化完成")
        return True
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return False

def start_main_app():
    """启动主应用"""
    print("🚀 启动正式的运维智能诊断系统...")
    print("📍 使用backend/app/main.py作为主程序")
    
    # 设置环境变量
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": str(Path(__file__).parent / "backend"),
        "DATABASE_URL": "postgresql://user:pass@localhost:5432/diagnosis",
        "REDIS_URL": "redis://localhost:6379",
        "OLLAMA_BASE_URL": "http://localhost:11434"
    })
    
    # 启动程序
    try:
        os.chdir("backend")
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "app.main:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--reload"
        ], env=env)
    except KeyboardInterrupt:
        print("\n👋 程序已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

def main():
    print("🎯 运维智能诊断系统启动器")
    print("=" * 50)
    
    # 检查数据库
    if not check_database():
        print("🔧 需要初始化数据库...")
        if not init_database():
            print("❌ 数据库初始化失败，程序退出")
            sys.exit(1)
    
    # 启动主程序
    start_main_app()

if __name__ == "__main__":
    main()