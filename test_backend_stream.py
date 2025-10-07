#!/usr/bin/env python3
"""直接测试后端API"""
import asyncio
import httpx
import json

async def test_backend_stream():
    try:
        async with httpx.AsyncClient() as client:
            # 先获取token
            print("获取访问令牌...")
            auth_payload = {
                "username": "test_user",
                "password": "test_password"
            }
            
            response = await client.post(
                "http://localhost:8000/api/v1/auth/login",
                json=auth_payload,
                timeout=10.0
            )
            
            if response.status_code != 200:
                print(f"登录失败: {response.status_code} - {response.text}")
                # 尝试注册
                print("尝试注册用户...")
                register_payload = {
                    "username": "test_user",
                    "password": "test_password",
                    "email": "test@example.com"
                }
                
                response = await client.post(
                    "http://localhost:8000/api/v1/auth/register",
                    json=register_payload,
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    print(f"注册失败: {response.status_code} - {response.text}")
                    return
                
                # 重新登录
                response = await client.post(
                    "http://localhost:8000/api/v1/auth/login",
                    json=auth_payload,
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    print(f"登录仍然失败: {response.status_code} - {response.text}")
                    return
            
            auth_data = response.json()
            token = auth_data["access_token"]
            print(f"Token获取成功: {token[:20]}...")
            # 先创建会话
            print("创建测试会话...")
            session_payload = {
                "problem_description": "测试服务器响应慢的问题",
                "initial_context": {"test": "true"}
            }
            
            response = await client.post(
                "http://localhost:8000/api/v1/diagnosis/sessions",
                json=session_payload,
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0
            )
            
            if response.status_code != 200:
                print(f"创建会话失败: {response.status_code} - {response.text}")
                return
                
            session_data = response.json()
            session_id = session_data["id"]
            print(f"会话创建成功: {session_id}")
            
            # 测试流式诊断
            print("测试流式诊断...")
            stream_payload = {
                "message": "服务器响应很慢",
                "message_type": "user",
                "context": {"timestamp": "2025-10-04T10:00:00Z"}
            }
            
            response = await client.post(
                f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
                json=stream_payload,
                headers={"Authorization": f"Bearer {token}"},
                timeout=60.0
            )
            
            print(f"流式请求状态: {response.status_code}")
            if response.status_code == 200:
                line_count = 0
                async for line in response.aiter_lines():
                    line_count += 1
                    print(f"第{line_count}行: {line}")
                    
                    if line.startswith('data: '):
                        data_str = line[6:]  # 移除'data: '前缀
                        if data_str == '[DONE]':
                            print("收到完成信号")
                            break
                        try:
                            event = json.loads(data_str)
                            print(f"事件: {event}")
                        except:
                            print(f"解析失败: {data_str}")
                    
                    if line_count > 20:  # 限制行数
                        print("强制停止...")
                        break
                        
            else:
                print(f"流式请求失败: {response.text}")
                
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_backend_stream())