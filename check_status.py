#!/usr/bin/env python3
"""
检查运维智能诊断系统状态
"""

import requests
import json
import subprocess
import sys

def check_service(url, name):
    """检查服务状态"""
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return f"✅ {name}: 运行正常"
        else:
            return f"⚠️  {name}: 状态码 {response.status_code}"
    except requests.exceptions.RequestException as e:
        return f"❌ {name}: 连接失败 ({str(e)[:50]}...)"

def check_docker_services():
    """检查Docker服务状态"""
    try:
        result = subprocess.run(['docker', 'compose', '-f', 'docker-compose.simple.yml', 'ps'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            return f"✅ Docker服务: 运行正常"
        else:
            return f"⚠️  Docker服务: {result.stderr[:50]}..."
    except Exception as e:
        return f"❌ Docker服务: 检查失败 ({str(e)[:50]}...)"

def main():
    print("🔧 运维智能诊断系统 - 状态检查")
    print("=" * 50)
    
    # 检查Docker基础服务
    print("\n📋 基础服务状态:")
    print(check_docker_services())
    print(check_service("http://localhost:5432", "PostgreSQL数据库"))
    print(check_service("http://localhost:6379", "Redis缓存"))
    print(check_service("http://localhost:11434", "Ollama大模型"))
    
    # 检查应用服务
    print("\n🚀 应用服务状态:")
    print(check_service("http://localhost:8000", "后端API服务"))
    print(check_service("http://localhost:8000/docs", "API文档"))
    print(check_service("http://localhost:3000", "前端React应用"))
    
    # 检查详细健康状态
    print("\n🔍 详细健康检查:")
    try:
        response = requests.get("http://localhost:8000/api/v1/health", timeout=5)
        if response.status_code == 200:
            health_data = response.json()
            print(f"📊 系统状态: {health_data.get('status', 'unknown')}")
            
            components = health_data.get('components', {})
            for component, status in components.items():
                status_icon = "✅" if status.get('status') == 'healthy' else "⚠️"
                print(f"   {status_icon} {component}: {status.get('status', 'unknown')}")
                
                if 'available_models' in status:
                    models = status['available_models']
                    print(f"      可用模型: {', '.join(models)}")
        else:
            print(f"❌ 健康检查失败: 状态码 {response.status_code}")
    except Exception as e:
        print(f"❌ 健康检查失败: {str(e)}")
    
    # 显示访问地址
    print("\n🌐 访问地址:")
    print("   - 前端应用: http://localhost:3000")
    print("   - 后端API: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/api/v1/health")
    
    print("\n💡 提示:")
    print("   - 按 Ctrl+C 停止后端服务")
    print("   - 在前端目录按 Ctrl+C 停止前端服务")
    print("   - 运行 'docker compose -f docker-compose.simple.yml down' 停止Docker服务")

if __name__ == "__main__":
    main()