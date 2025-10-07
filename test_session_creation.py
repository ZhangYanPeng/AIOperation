#!/usr/bin/env python3
"""
测试会话创建API的简单脚本
"""
import requests
import json

def test_create_session():
    """测试创建会话"""
    base_url = "http://localhost:8001/api/v1"
    
    print("🔐 步骤1: 尝试注册默认用户...")
    try:
        register_response = requests.post(
            f"{base_url}/auth/register",
            json={
                "username": "admin",
                "password": "admin123", 
                "email": "admin@example.com",
                "full_name": "Administrator"
            },
            timeout=10
        )
        print(f"注册响应: {register_response.status_code}")
    except Exception as e:
        print(f"注册请求失败: {e}")
    
    print("\n🔐 步骤2: 登录获取token...")
    try:
        login_response = requests.post(
            f"{base_url}/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            print(f"✅ 登录成功，token: {token[:20]}...")
        else:
            print(f"❌ 登录失败: {login_response.status_code} - {login_response.text}")
            return
    except Exception as e:
        print(f"❌ 登录请求异常: {e}")
        return
    
    print("\n📝 步骤3: 创建会话...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        session_data = {
            "problem_description": "测试问题：前端422错误排查",
            "initial_context": {
                "test_type": "session_creation",
                "frontend_issue": "422_unprocessable_entity"
            }
        }
        
        print(f"请求数据: {json.dumps(session_data, indent=2, ensure_ascii=False)}")
        
        session_response = requests.post(
            f"{base_url}/diagnosis/sessions",
            json=session_data,
            headers=headers,
            timeout=10
        )
        
        print(f"创建会话响应状态: {session_response.status_code}")
        print(f"响应头: {dict(session_response.headers)}")
        print(f"响应内容: {session_response.text}")
        
        if session_response.status_code == 200:
            session_info = session_response.json()
            print(f"✅ 会话创建成功:")
            print(f"   会话ID: {session_info.get('id')}")
            print(f"   问题描述: {session_info.get('problem_description')}")
            print(f"   状态: {session_info.get('status')}")
        elif session_response.status_code == 422:
            print(f"❌ 422错误详情:")
            try:
                error_detail = session_response.json()
                print(f"   错误详情: {json.dumps(error_detail, indent=2, ensure_ascii=False)}")
            except:
                print(f"   原始错误响应: {session_response.text}")
        else:
            print(f"❌ 其他错误: {session_response.status_code}")
            
    except Exception as e:
        print(f"❌ 创建会话请求异常: {e}")

if __name__ == "__main__":
    test_create_session()