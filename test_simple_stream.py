#!/usr/bin/env python3
"""
简化的流式日志测试脚本
专门测试后端是否能实时输出token日志
"""
import requests
import json
import time
from datetime import datetime

def test_stream_logs():
    """测试流式日志的实时性"""
    print(f"[{datetime.now()}] 开始测试...")
    
    # 首先注册并登录admin用户（自动创建）
    try:
        # 尝试登录，如果失败就注册
        login_response = requests.post(
            "http://localhost:8001/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            print(f"[{datetime.now()}] 登录成功")
        else:
            # 登录失败，尝试注册
            print(f"[{datetime.now()}] 登录失败，尝试注册用户...")
            register_response = requests.post(
                "http://localhost:8001/api/v1/auth/register",
                json={
                    "username": "admin",
                    "password": "admin123",
                    "email": "admin@example.com"
                },
                timeout=10
            )
            
            if register_response.status_code == 200:
                print(f"[{datetime.now()}] 注册成功，重新登录...")
                login_response = requests.post(
                    "http://localhost:8001/api/v1/auth/login",
                    json={"username": "admin", "password": "admin123"},
                    timeout=10
                )
                token = login_response.json()["access_token"]
            else:
                print(f"[{datetime.now()}] 注册也失败了，错误: {register_response.text}")
                return
                
    except Exception as e:
        print(f"[{datetime.now()}] 认证过程异常: {e}")
        return
    
    # 创建会话
    try:
        headers = {"Authorization": f"Bearer {token}"}
        session_response = requests.post(
            "http://localhost:8001/api/v1/diagnosis/sessions",
            json={
                "problem_description": "测试服务器响应慢的问题 - 流式日志实时性测试",
                "initial_context": {"test_type": "stream_logs"}
            },
            headers=headers,
            timeout=10
        )
        
        if session_response.status_code == 200:
            session_id = session_response.json()["id"]
            print(f"[{datetime.now()}] 会话创建成功: {session_id}")
        else:
            print(f"[{datetime.now()}] 会话创建失败: {session_response.text}")
            return
            
    except Exception as e:
        print(f"[{datetime.now()}] 会话创建异常: {e}")
        return
    
    # 发送流式请求
    print(f"[{datetime.now()}] 发送流式请求...")
    print("=" * 60)
    print("🔍 请观察后端控制台的日志输出时机:")
    print("✅ 正确行为: 每个token生成时立即打印日志")
    print("❌ 错误行为: 所有token生成完毕后批量打印日志")
    print("=" * 60)
    
    try:
        stream_response = requests.post(
            f"http://localhost:8001/api/v1/diagnosis/sessions/{session_id}/stream",
            json={
                "message": "帮我分析一下Linux系统内存使用率高的常见原因和解决方案。",
                "message_type": "user",
                "context": {}
            },
            headers=headers,
            stream=True,
            timeout=60
        )
        
        if stream_response.status_code == 200:
            print(f"[{datetime.now()}] 流式响应开始...")
            token_count = 0
            start_time = time.time()
            
            for line in stream_response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        
                        if data_str == '[DONE]':
                            print(f"[{datetime.now()}] 流式响应完成")
                            break
                        
                        try:
                            data = json.loads(data_str)
                            if data.get('type') == 'token':
                                token_count += 1
                                current_time = time.time()
                                elapsed = current_time - start_time
                                token_content = data.get('token', '')[:10]
                                print(f"[{datetime.now()}] Token#{token_count} (t={elapsed:.1f}s): '{token_content}...'")
                        except json.JSONDecodeError:
                            pass
            
            total_time = time.time() - start_time
            print(f"[{datetime.now()}] 完成! 总计{token_count}个token，耗时{total_time:.1f}秒")
        else:
            print(f"[{datetime.now()}] 流式请求失败: {stream_response.text}")
            
    except Exception as e:
        print(f"[{datetime.now()}] 流式请求异常: {e}")

if __name__ == "__main__":
    test_stream_logs()