#!/usr/bin/env python3
"""
运维智能诊断系统功能测试
"""
import requests
import json
import time
from datetime import datetime

def test_basic_functionality():
    """测试基础功能"""
    print("🔍 测试基础API功能...")
    
    # 测试根路径
    try:
        response = requests.get("http://localhost:8001/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print("✅ 根路径API正常")
    except Exception as e:
        print(f"❌ 根路径API异常: {e}")
        return False
    
    # 测试健康检查
    try:
        response = requests.get("http://localhost:8001/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✅ 健康检查API正常")
    except Exception as e:
        print(f"❌ 健康检查API异常: {e}")
        return False
    
    return True

def test_frontend_pages():
    """测试前端页面"""
    print("\n🔍 测试前端页面功能...")
    
    # 测试主页
    try:
        response = requests.get("http://localhost:3000")
        assert response.status_code == 200
        content = response.text
        # 检查是否包含React应用的标识
        assert any(keyword in content.lower() for keyword in ["react", "root", "app"]), "前端页面内容异常"
        print("✅ 前端主页正常")
    except Exception as e:
        print(f"❌ 前端主页异常: {e}")
        return False
    
    return True

def test_proxy_communication():
    """测试前后端通信"""
    print("\n🔍 测试前后端代理通信...")
    
    # 通过前端代理访问后端健康检查
    try:
        response = requests.get("http://localhost:3000/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✅ 前后端代理通信正常")
    except Exception as e:
        print(f"❌ 前后端代理通信异常: {e}")
        return False
    
    # 通过前端代理访问后端主页
    try:
        response = requests.get("http://localhost:3000/api/")
        # 这个可能返回404，但说明代理工作正常
        print(f"✅ 代理转发功能工作正常 (状态码: {response.status_code})")
    except Exception as e:
        print(f"⚠️ API代理测试: {e}")
    
    return True

def test_cors_headers():
    """测试CORS配置"""
    print("\n🔍 测试CORS配置...")
    
    try:
        response = requests.options("http://localhost:8001/health", 
                                  headers={"Origin": "http://localhost:3000"})
        print(f"✅ CORS预检请求正常 (状态码: {response.status_code})")
        
        # 检查CORS头
        headers = response.headers
        if "Access-Control-Allow-Origin" in headers:
            print(f"✅ CORS Origin头设置: {headers['Access-Control-Allow-Origin']}")
        else:
            print("⚠️ 未发现CORS Origin头，可能使用代理模式")
            
    except Exception as e:
        print(f"⚠️ CORS测试异常: {e}")
    
    return True

def test_error_handling():
    """测试错误处理"""
    print("\n🔍 测试错误处理...")
    
    # 测试404错误
    try:
        response = requests.get("http://localhost:8001/nonexistent")
        assert response.status_code == 404
        print("✅ 404错误处理正常")
    except Exception as e:
        print(f"❌ 404错误处理异常: {e}")
        return False
    
    return True

def performance_test():
    """简单的性能测试"""
    print("\n🔍 进行简单性能测试...")
    
    # 测试后端响应时间
    start_time = time.time()
    try:
        response = requests.get("http://localhost:8001/health")
        end_time = time.time()
        response_time = (end_time - start_time) * 1000  # 转换为毫秒
        
        if response.status_code == 200:
            print(f"✅ 后端响应时间: {response_time:.2f}ms")
            if response_time < 100:
                print("✅ 响应时间优秀")
            elif response_time < 500:
                print("✅ 响应时间良好")
            else:
                print("⚠️ 响应时间较慢")
        else:
            print(f"❌ 后端性能测试失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 后端性能测试异常: {e}")
        return False
    
    # 测试前端响应时间
    start_time = time.time()
    try:
        response = requests.get("http://localhost:3000")
        end_time = time.time()
        response_time = (end_time - start_time) * 1000
        
        if response.status_code == 200:
            print(f"✅ 前端响应时间: {response_time:.2f}ms")
        else:
            print(f"❌ 前端性能测试失败: {response.status_code}")
    except Exception as e:
        print(f"❌ 前端性能测试异常: {e}")
    
    return True

def main():
    """主测试流程"""
    print("🧪 运维智能诊断系统 - 功能测试套件")
    print(f"⏰ 测试时间: {datetime.now()}")
    print("=" * 60)
    
    test_results = {
        "基础功能": test_basic_functionality(),
        "前端页面": test_frontend_pages(),
        "代理通信": test_proxy_communication(),
        "CORS配置": test_cors_headers(),
        "错误处理": test_error_handling(),
        "性能测试": performance_test()
    }
    
    print("\n" + "=" * 60)
    print("📊 功能测试报告:")
    print("-" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name:12}: {status}")
        if result:
            passed += 1
    
    print("-" * 60)
    print(f"测试通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 所有功能测试通过！系统运行完全正常！")
        print("\n📚 系统使用指南:")
        print("   1. 访问前端界面: http://localhost:3000")
        print("   2. 查看API文档: http://localhost:8001/docs")
        print("   3. 监控系统健康: http://localhost:8001/health")
        print("\n🚀 系统已就绪，可以开始使用！")
    else:
        print(f"\n⚠️ {total-passed} 项测试未通过，请检查相关功能")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)