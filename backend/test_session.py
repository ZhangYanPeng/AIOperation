#!/usr/bin/env python3
"""
测试会话创建和ID问题
"""
import asyncio
import httpx
import json

async def test_session_creation():
    """测试会话创建"""
    base_url = "http://localhost:8000/api/v1"
    
    # 首先登录获取token
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            # 登录
            print("🔐 尝试登录...")
            login_response = await client.post(f"{base_url}/auth/login", json=login_data)
            print(f"登录响应状态: {login_response.status_code}")
            print(f"登录响应内容: {login_response.text[:200]}...")
            
            if login_response.status_code != 200:
                print("❌ 登录失败")
                return
                
            token_data = login_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                print("❌ 未获取到访问令牌")
                return
                
            print(f"✅ 登录成功，令牌: {access_token[:20]}...")
            
            # 创建会话
            print("\n📝 创建诊断会话...")
            headers = {"Authorization": f"Bearer {access_token}"}
            session_data = {
                "problem_description": "测试问题：服务器CPU使用率过高",
                "initial_context": {
                    "created_from": "test_script",
                    "timestamp": "2025-10-04T04:00:00Z"
                }
            }
            
            session_response = await client.post(
                f"{base_url}/diagnosis/sessions", 
                json=session_data,
                headers=headers
            )
            
            print(f"创建会话响应状态: {session_response.status_code}")
            print(f"创建会话响应内容: {session_response.text}")
            
            if session_response.status_code == 200:
                session_info = session_response.json()
                print(f"✅ 会话创建成功")
                print(f"   会话ID: {session_info.get('id')}")
                print(f"   问题描述: {session_info.get('problem_description')}")
                print(f"   状态: {session_info.get('status')}")
                print(f"   创建时间: {session_info.get('created_at')}")
                
                # 测试获取会话列表
                print("\n📋 获取会话列表...")
                list_response = await client.get(f"{base_url}/diagnosis/sessions", headers=headers)
                print(f"会话列表响应状态: {list_response.status_code}")
                
                if list_response.status_code == 200:
                    sessions_data = list_response.json()
                    print(f"会话列表结构: {json.dumps(sessions_data, indent=2, ensure_ascii=False)[:500]}...")
                    
                return session_info.get('id')
            else:
                print("❌ 创建会话失败")
                
        except Exception as e:
            print(f"❌ 测试异常: {e}")

if __name__ == "__main__":
    asyncio.run(test_session_creation())