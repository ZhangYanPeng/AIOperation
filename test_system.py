#!/usr/bin/env python3
"""
系统完整性测试脚本
"""
import requests
import json
import time
from datetime import datetime

def test_backend():
    """测试后端服务"""
    print("🔍 测试后端服务...")
    
    # 测试健康检查
    try:
        response = requests.get("http://localhost:8001/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 健康检查通过: {data['status']}")
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 健康检查异常: {e}")
        return False
    
    # 测试主页
    try:
        response = requests.get("http://localhost:8001/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 主页响应正常: {data['message']}")
        else:
            print(f"❌ 主页响应失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 主页异常: {e}")
        return False
    
    # 测试API文档页面
    try:
        response = requests.get("http://localhost:8001/docs", timeout=5)
        if response.status_code == 200:
            print(f"✅ API文档页面正常 (长度: {len(response.text)} 字符)")
        else:
            print(f"❌ API文档页面失败: {response.status_code}")
    except Exception as e:
        print(f"❌ API文档页面异常: {e}")
    
    return True

def test_frontend():
    """测试前端服务"""
    print("\n🔍 测试前端服务...")
    
    try:
        response = requests.get("http://localhost:3000", timeout=10)
        if response.status_code == 200:
            content = response.text
            if "AI Operation" in content or "运维智能" in content or "react" in content.lower():
                print("✅ 前端页面加载正常")
                return True
            else:
                print("❌ 前端页面内容异常")
                return False
        else:
            print(f"❌ 前端服务响应失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 前端服务异常: {e}")
        return False

def test_proxy():
    """测试前端代理功能"""
    print("\n🔍 测试前端代理功能...")
    
    # 通过前端代理访问后端API
    try:
        response = requests.get("http://localhost:3000/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 代理功能正常: {data['status']}")
            return True
        else:
            print(f"❌ 代理功能失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 代理功能异常: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始系统完整性测试")
    print(f"⏰ 测试时间: {datetime.now()}")
    print("=" * 50)
    
    backend_ok = test_backend()
    frontend_ok = test_frontend()
    proxy_ok = test_proxy()
    
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    print(f"后端服务: {'✅ 正常' if backend_ok else '❌ 异常'}")
    print(f"前端服务: {'✅ 正常' if frontend_ok else '❌ 异常'}")
    print(f"代理功能: {'✅ 正常' if proxy_ok else '❌ 异常'}")
    
    if backend_ok and frontend_ok and proxy_ok:
        print("\n🎉 系统整体运行正常！")
        print("📱 可以通过以下地址访问:")
        print("   - 前端界面: http://localhost:3000")
        print("   - 后端API: http://localhost:8001")
        print("   - API文档: http://localhost:8001/docs")
        return True
    else:
        print("\n⚠️ 系统存在问题，请检查相关服务")
        return False

if __name__ == "__main__":
    main()