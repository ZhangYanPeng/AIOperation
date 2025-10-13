#!/usr/bin/env python3
"""
运维智能诊断系统启动脚本
"""

import sys
import os
import subprocess
import time
from pathlib import Path

def check_python_version():
    """检查 Python 版本"""
    if sys.version_info < (3, 9):
        print("❌ 错误：需要 Python 3.9 或更高版本")
        print(f"当前版本：{sys.version}")
        sys.exit(1)
    print(f"✅ Python 版本检查通过：{sys.version}")

def check_docker():
    """检查 Docker 是否可用"""
    try:
        result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker 检查通过：{result.stdout.strip()}")
            return True
        else:
            print("❌ Docker 未安装或不可用")
            return False
    except FileNotFoundError:
        print("❌ Docker 未安装")
        return False

def check_docker_compose():
    """检查 Docker Compose 是否可用"""
    try:
        # 尝试 docker compose（新版本）
        result = subprocess.run(['docker', 'compose', 'version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker Compose 检查通过：{result.stdout.strip()}")
            return 'docker compose'
        
        # 尝试 docker-compose（旧版本）
        result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker Compose 检查通过：{result.stdout.strip()}")
            return 'docker-compose'
        
        print("❌ Docker Compose 未安装或不可用")
        return None
    except FileNotFoundError:
        print("❌ Docker Compose 未安装")
        return None

def create_env_file():
    """创建 .env 文件"""
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists() and env_example.exists():
        print("📝 创建 .env 配置文件...")
        import shutil
        shutil.copy(env_example, env_file)
        print("✅ .env 文件创建完成，请根据需要修改配置")
    elif env_file.exists():
        print("✅ .env 文件已存在")
    else:
        print("⚠️  .env.example 文件不存在，使用默认配置")

def start_services(compose_cmd):
    """启动 Docker 服务"""
    print("\n🚀 启动基础服务...")
    print("⏳ 首次启动需要下载大模型（约5-10分钟），请耐心等待...")
    
    # 启动服务
    cmd = compose_cmd.split() + ['up', '-d']
    try:
        result = subprocess.run(cmd, check=True)
        print("✅ 基础服务启动成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 服务启动失败：{e}")
        return False

def wait_for_services():
    """等待服务就绪"""
    print("\n⏳ 等待服务就绪...")
    
    services = {
        'PostgreSQL': 'http://localhost:5432',
        'Redis': 'http://localhost:6379', 
        'Elasticsearch': 'http://localhost:9200',
        'Ollama': 'http://localhost:11434',
        'Elasticsearch': 'http://localhost:9200'
    }
    
    import time
    import urllib.request
    import urllib.error
    
    max_wait = 300  # 最大等待5分钟
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        ready_count = 0
        
        # 检查 Ollama（最重要的服务）
        try:
            response = urllib.request.urlopen('http://localhost:11434/api/tags', timeout=5)
            if response.status == 200:
                print("✅ Ollama 服务就绪")
                ready_count += 1
        except:
            pass
        
        # 检查 Elasticsearch
        try:
            response = urllib.request.urlopen('http://localhost:9200/_cluster/health', timeout=5)
            if response.status == 200:
                print("✅ Elasticsearch 服务就绪")
                ready_count += 1
        except:
            pass
        
        if ready_count >= 2:  # 关键服务就绪即可
            break
            
        print("⏳ 服务启动中，请稍候...")
        time.sleep(10)
    
    print("✅ 基础服务检查完成")

def install_dependencies():
    """安装 Python 依赖"""
    print("\n📦 安装 Python 依赖...")
    
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                      check=True, capture_output=True)
        print("✅ Python 依赖安装完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败：{e}")
        print("💡 建议：创建虚拟环境后再安装依赖")
        print("   python -m venv venv")
        print("   source venv/bin/activate  # Windows: venv\\Scripts\\activate")
        print("   pip install -r requirements.txt")
        return False

def start_application():
    """启动应用"""
    print("\n🚀 启动应用服务...")
    
    try:
        # 检查是否安装了 uvicorn
        subprocess.run([sys.executable, '-c', 'import uvicorn'], check=True, capture_output=True)
        
        print("🌐 应用启动中...")
        print("📍 访问地址：")
        print("   - 主页: http://localhost:8000")
        print("   - API文档: http://localhost:8000/docs")
        print("   - 健康检查: http://localhost:8000/api/v1/health")
        print("   - Kibana: http://localhost:5601")
        print("\n💡 按 Ctrl+C 停止服务")
        
        # 启动应用
        subprocess.run([
            sys.executable, '-m', 'uvicorn', 
            'main:app', 
            '--host', '0.0.0.0', 
            '--port', '8000', 
            '--reload'
        ])
        
    except subprocess.CalledProcessError:
        print("❌ uvicorn 未安装，请先安装依赖")
        return False
    except KeyboardInterrupt:
        print("\n🛑 应用已停止")
        return True

def main():
    """主函数"""
    print("🔧 运维智能诊断系统 - 环境检查与启动")
    print("=" * 50)
    
    # 环境检查
    check_python_version()
    
    if not check_docker():
        print("\n💡 请先安装 Docker：")
        print("   - Windows/Mac: https://www.docker.com/products/docker-desktop")
        print("   - Linux: https://docs.docker.com/engine/install/")
        sys.exit(1)
    
    compose_cmd = check_docker_compose()
    if not compose_cmd:
        print("\n💡 请安装 Docker Compose")
        sys.exit(1)
    
    # 准备配置
    create_env_file()
    
    # 启动服务
    if not start_services(compose_cmd):
        sys.exit(1)
    
    # 等待服务就绪
    wait_for_services()
    
    # 安装依赖
    if not install_dependencies():
        print("\n⚠️  依赖安装失败，但可以继续启动（如果已安装过）")
    
    # 启动应用
    start_application()

if __name__ == "__main__":
    main()