#!/usr/bin/env python3
"""调试流式响应问题的脚本"""

import requests
import json
import time

def test_stream_api():
    """测试流式API"""
    base_url = "http://localhost:8000"
    
    print("🔍 1. 测试健康检查...")
    try:
        health_response = requests.get(f"{base_url}/api/v1/health")
        print(f"✅ 健康检查状态: {health_response.status_code}")
        if health_response.status_code == 200:
            print(f"📊 响应内容: {health_response.json()}")
    except Exception as e:
        print(f"❌ 健康检查失败: {e}")
        return
    
    print("\n🔍 2. 尝试登录获取token...")
    try:
        # 尝试登录
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        login_response = requests.post(f"{base_url}/api/v1/auth/login", json=login_data)
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            print(f"✅ 登录成功，获取到token")
        else:
            print(f"❌ 登录失败: {login_response.status_code} - {login_response.text}")
            # 尝试注册
            print("🔍 3. 尝试注册新用户...")
            register_data = {
                "username": "admin",
                "password": "admin123",
                "email": "admin@example.com",
                "full_name": "Administrator"
            }
            register_response = requests.post(f"{base_url}/api/v1/auth/register", json=register_data)
            if register_response.status_code == 200:
                print("✅ 注册成功，重新登录...")
                login_response = requests.post(f"{base_url}/api/v1/auth/login", json=login_data)
                if login_response.status_code == 200:
                    token = login_response.json()["access_token"]
                    print(f"✅ 登录成功，获取到token")
                else:
                    print(f"❌ 登录仍然失败: {login_response.text}")
                    return
            else:
                print(f"❌ 注册失败: {register_response.text}")
                return
                
    except Exception as e:
        print(f"❌ 认证过程失败: {e}")
        return
    
    print("\n🔍 4. 创建测试会话...")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    try:
        session_data = {
            "problem_description": "测试问题：服务器响应缓慢",
            "initial_context": {"test": True}
        }
        session_response = requests.post(f"{base_url}/api/v1/diagnosis/sessions", 
                                       json=session_data, headers=headers)
        
        if session_response.status_code == 200:
            session_id = session_response.json()["id"]
            print(f"✅ 会话创建成功，ID: {session_id}")
        else:
            print(f"❌ 会话创建失败: {session_response.status_code} - {session_response.text}")
            return
            
    except Exception as e:
        print(f"❌ 创建会话失败: {e}")
        return
    
    print("\n🔍 5. 测试流式响应...")
    try:
        stream_data = {
            "message": "请帮我分析这个问题",
            "message_type": "user",
            "context": {"timestamp": time.time()}
        }
        
        print(f"📞 发送流式请求到: {base_url}/api/v1/diagnosis/sessions/{session_id}/stream")
        print(f"📦 请求数据: {stream_data}")
        
        stream_response = requests.post(
            f"{base_url}/api/v1/diagnosis/sessions/{session_id}/stream",
            json=stream_data,
            headers=headers,
            stream=True
        )
        
        print(f"📊 流式响应状态: {stream_response.status_code}")
        print(f"📋 响应头: {dict(stream_response.headers)}")
        
        if stream_response.status_code == 200:
            print("✅ 开始接收流式数据...")
            chunk_count = 0
            
            for line in stream_response.iter_lines(decode_unicode=True):
                if line:
                    chunk_count += 1
                    print(f"📦 Chunk #{chunk_count}: {line}")
                    
                    if line.startswith('data: '):
                        data = line[6:]  # 去掉 'data: ' 前缀
                        if data == '[DONE]':
                            print("🏁 接收到完成信号")
                            break
                        
                        try:
                            event = json.loads(data)
                            print(f"📋 解析事件: {event}")
                            
                            if event.get('type') == 'error':
                                print(f"❌ 收到错误事件: {event.get('message')}")
                            
                        except json.JSONDecodeError as e:
                            print(f"⚠️ JSON解析失败: {e} - 原始数据: {data}")
                    
                    # 限制输出数量避免过多日志
                    if chunk_count > 50:
                        print("⚠️ 数据量过大，停止接收")
                        break
            
            print(f"✅ 流式数据接收完成，共收到 {chunk_count} 个chunk")
                        
        else:
            print(f"❌ 流式请求失败: {stream_response.text}")
            
    except Exception as e:
        print(f"❌ 流式请求异常: {e}")

if __name__ == "__main__":
    test_stream_api()