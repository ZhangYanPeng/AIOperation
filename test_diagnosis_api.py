#!/usr/bin/env python3
"""
诊断会话API测试
"""
import requests
import json

def test_diagnosis_sessions():
    """测试诊断会话相关API"""
    print("🔍 测试诊断会话API...")
    
    # 1. 测试获取会话列表
    print("\n📋 测试获取会话列表...")
    try:
        response = requests.get(
            "http://localhost:8001/api/v1/diagnosis/sessions?page=1&size=50",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 会话列表获取成功")
            print(f"📊 总会话数: {data.get('total', 0)}")
            print(f"📄 当前页: {data.get('page', 0)} / 总页数: {data.get('pages', 0)}")
            
            sessions = data.get('items', [])
            for i, session in enumerate(sessions[:3]):  # 只显示前3个
                print(f"   会话{i+1}: {session.get('id')} - {session.get('problem_description')} [{session.get('status')}]")
            
            return True
        else:
            print(f"❌ 会话列表获取失败: {response.status_code}")
            print(f"响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 会话列表API异常: {e}")
        return False

def test_create_session():
    """测试创建新会话"""
    print("\n➕ 测试创建新会话...")
    
    session_data = {
        "problem_description": "测试网络连接问题，无法访问外部服务"
    }
    
    try:
        response = requests.post(
            "http://localhost:8001/api/v1/diagnosis/sessions",
            json=session_data,
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ 会话创建成功")
            print(f"🆔 会话ID: {data.get('id')}")
            print(f"📝 问题描述: {data.get('problem_description')}")
            print(f"📊 状态: {data.get('status')}")
            return True
        else:
            print(f"❌ 会话创建失败: {response.status_code}")
            print(f"响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 创建会话API异常: {e}")
        return False

def test_frontend_integration():
    """测试前端集成"""
    print("\n🌐 测试前端代理集成...")
    
    try:
        # 通过前端代理访问会话列表
        response = requests.get(
            "http://localhost:3000/api/v1/diagnosis/sessions?page=1&size=20",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 前端代理访问成功")
            print(f"📊 通过代理获取到 {len(data.get('items', []))} 个会话")
            return True
        else:
            print(f"❌ 前端代理访问失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 前端代理异常: {e}")
        return False

def main():
    print("🧪 诊断会话API功能测试")
    print("=" * 50)
    
    results = {
        "获取会话列表": test_diagnosis_sessions(),
        "创建新会话": test_create_session(),
        "前端代理集成": test_frontend_integration()
    }
    
    print("\n" + "=" * 50)
    print("📊 诊断API测试结果:")
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 所有诊断API测试通过！")
        print("\n📱 现在前端应该可以正常显示会话列表了！")
        print("🔗 访问前端: http://localhost:3000")
        print("🔐 使用账号: admin / admin123")
    else:
        print("\n⚠️ 部分测试失败，请检查相关配置")
    
    return all_passed

if __name__ == "__main__":
    main()