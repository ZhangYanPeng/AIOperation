#!/usr/bin/env python3
"""
登录功能专项测试
"""
import requests
import json

def test_login_api():
    """测试登录API"""
    print("🔐 测试登录API功能...")
    
    # 测试登录
    login_url = "http://localhost:8001/api/v1/auth/login"
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    
    try:
        response = requests.post(login_url, json=login_data, timeout=10)
        print(f"📤 登录请求发送到: {login_url}")
        print(f"📦 请求数据: {json.dumps(login_data, indent=2)}")
        print(f"📊 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ 登录成功！")
            print(f"🔑 获取到access_token: {data.get('access_token', 'N/A')[:20]}...")
            print(f"👤 用户信息: {data.get('user', {}).get('username', 'N/A')}")
            print(f"📝 完整响应:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return True
        else:
            print(f"❌ 登录失败: {response.status_code}")
            print(f"📝 错误响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 登录请求异常: {e}")
        return False

def test_auth_flow():
    """测试完整认证流程"""
    print("\n🔄 测试完整认证流程...")
    
    # 1. 登录获取token
    login_response = requests.post(
        "http://localhost:8001/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    
    if login_response.status_code != 200:
        print("❌ 登录失败，无法继续测试")
        return False
        
    token_data = login_response.json()
    access_token = token_data['access_token']
    print(f"✅ 步骤1: 登录成功，获取token")
    
    # 2. 使用token访问受保护的端点
    headers = {"Authorization": f"Bearer {access_token}"}
    me_response = requests.get(
        "http://localhost:8001/api/v1/auth/me",
        headers=headers
    )
    
    if me_response.status_code == 200:
        user_data = me_response.json()
        print(f"✅ 步骤2: 成功获取用户信息 - {user_data.get('username')}")
        return True
    else:
        print(f"❌ 步骤2: 获取用户信息失败 - {me_response.status_code}")
        return False

def test_frontend_auth():
    """测试前端认证兼容性"""
    print("\n🌐 测试前端认证兼容性...")
    
    # 通过前端代理访问登录API
    try:
        response = requests.post(
            "http://localhost:3000/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ 前端代理登录成功")
            return True
        else:
            print(f"❌ 前端代理登录失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 前端代理登录异常: {e}")
        return False

def main():
    print("🧪 登录功能专项测试")
    print("=" * 50)
    
    results = {
        "直接API登录": test_login_api(),
        "完整认证流程": test_auth_flow(),
        "前端代理登录": test_frontend_auth()
    }
    
    print("\n" + "=" * 50)
    print("📊 登录测试结果:")
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 所有登录测试通过！前端现在可以正常登录了！")
        print("\n📱 使用说明:")
        print("1. 访问前端: http://localhost:3000")
        print("2. 使用测试账号: admin / admin123")
        print("3. 点击登录按钮即可成功登录")
    else:
        print("\n⚠️ 部分登录测试失败，请检查相关配置")
    
    return all_passed

if __name__ == "__main__":
    main()