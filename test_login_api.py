#!/usr/bin/env python3
"""
测试登录API和用户信息获取
"""

import requests
import json

def test_login_api():
    """测试登录API"""
    
    API_BASE = 'http://localhost:8000/api/v1'
    
    print("🧪 测试登录API...")
    
    # 1. 测试登录
    print("\n1️⃣ 测试登录...")
    try:
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        
        response = requests.post(f"{API_BASE}/auth/login", json=login_data)
        print(f"   登录响应状态: {response.status_code}")
        
        if response.ok:
            data = response.json()
            print(f"   ✅ 登录成功")
            print(f"   Token: {data.get('access_token', 'N/A')}")
            print(f"   用户信息: {json.dumps(data.get('user', {}), ensure_ascii=False, indent=2)}")
            
            token = data.get('access_token')
            
            # 2. 测试获取当前用户信息
            print("\n2️⃣ 测试获取当前用户信息...")
            headers = {"Authorization": f"Bearer {token}"}
            
            me_response = requests.get(f"{API_BASE}/auth/me", headers=headers)
            print(f"   用户信息响应状态: {me_response.status_code}")
            
            if me_response.ok:
                user_data = me_response.json()
                print(f"   ✅ 用户信息获取成功")
                print(f"   用户数据: {json.dumps(user_data, ensure_ascii=False, indent=2)}")
            else:
                print(f"   ❌ 用户信息获取失败: {me_response.text}")
                
        else:
            print(f"   ❌ 登录失败: {response.text}")
            
    except Exception as e:
        print(f"   ❌ 测试出错: {e}")

if __name__ == "__main__":
    test_login_api()