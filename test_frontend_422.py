#!/usr/bin/env python3
"""
模拟前端请求的测试脚本，复现422错误
"""
import requests
import json

def test_frontend_session_creation():
    """模拟前端创建会话请求"""
    base_url = "http://localhost:8001/api/v1"
    token = None
    headers = None
    
    print("🔐 步骤1: 获取认证token...")
    try:
        # 模拟前端的自动认证流程
        login_response = requests.post(
            f"{base_url}/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            print(f"✅ 登录成功，token: {token[:20]}...")
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
        else:
            print(f"❌ 登录失败: {login_response.status_code} - {login_response.text}")
            return
    except Exception as e:
        print(f"❌ 登录请求异常: {e}")
        return
    
    print("\n📝 步骤2: 模拟前端创建会话请求...")
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # 这是前端实际发送的数据结构
        session_data = {
            "problem_description": "前端测试：服务器响应慢的问题",
            "initial_context": {
                "created_from": "web_interface",
                "timestamp": "2025-10-07T07:30:00.000Z"
            }
        }
        
        print(f"请求头: {json.dumps(headers, indent=2)}")
        print(f"请求数据: {json.dumps(session_data, indent=2, ensure_ascii=False)}")
        
        session_response = requests.post(
            f"{base_url}/diagnosis/sessions",
            json=session_data,
            headers=headers,
            timeout=10
        )
        
        print(f"\n响应状态: {session_response.status_code}")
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
            print(f"   错误内容: {session_response.text}")
            
    except Exception as e:
        print(f"❌ 创建会话请求异常: {e}")

    print("\n📝 步骤3: 测试字段验证...")
    # 测试各种可能导致422的情况
    
    # 确保 headers 存在
    if 'headers' not in locals():
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    test_cases = [
        {
            "name": "空的问题描述",
            "data": {
                "problem_description": "",
                "initial_context": {}
            }
        },
        {
            "name": "过短的问题描述",
            "data": {
                "problem_description": "短",
                "initial_context": {}
            }
        },
        {
            "name": "缺少问题描述字段",
            "data": {
                "initial_context": {}
            }
        },
        {
            "name": "问题描述字段名错误",
            "data": {
                "problem_desc": "测试问题描述",
                "initial_context": {}
            }
        }
    ]
    
    for test_case in test_cases:
        print(f"\n🧪 测试用例: {test_case['name']}")
        try:
            test_response = requests.post(
                f"{base_url}/diagnosis/sessions",
                json=test_case['data'],
                headers=headers,
                timeout=10
            )
            print(f"   状态: {test_response.status_code}")
            if test_response.status_code == 422:
                try:
                    error_detail = test_response.json()
                    print(f"   错误: {json.dumps(error_detail, ensure_ascii=False)}")
                except:
                    print(f"   错误: {test_response.text}")
        except Exception as e:
            print(f"   异常: {e}")

if __name__ == "__main__":
    test_frontend_session_creation()