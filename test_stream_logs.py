#!/usr/bin/env python3
"""
测试流式日志实时性的脚本
用于验证后端是否真正实时输出日志，而非缓冲后批量输出
"""
import asyncio
import aiohttp
import json
import time
from datetime import datetime

async def test_stream_diagnosis():
    """测试流式诊断功能的日志实时性"""
    print(f"[{datetime.now()}] 开始测试流式诊断日志实时性...")
    
    # 首先进行认证
    async with aiohttp.ClientSession() as session:
        # 登录获取token
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        
        print(f"[{datetime.now()}] 尝试登录...")
        try:
            async with session.post("http://localhost:8001/api/v1/auth/login", json=login_data) as response:
                if response.status == 200:
                    auth_result = await response.json()
                    token = auth_result.get("access_token")
                    print(f"[{datetime.now()}] 登录成功，获得token")
                else:
                    print(f"[{datetime.now()}] 登录失败，状态码: {response.status}")
                    return
        except Exception as e:
            print(f"[{datetime.now()}] 登录异常: {e}")
            return
        
        # 创建会话
        print(f"[{datetime.now()}] 创建诊断会话...")
        session_data = {
            "title": "流式日志测试会话",
            "description": "测试流式响应的日志实时性"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        try:
            async with session.post(
                "http://localhost:8001/api/v1/diagnosis/sessions", 
                json=session_data,
                headers=headers
            ) as response:
                if response.status == 200:
                    session_result = await response.json()
                    session_id = session_result.get("id")
                    print(f"[{datetime.now()}] 会话创建成功，ID: {session_id}")
                else:
                    print(f"[{datetime.now()}] 会话创建失败，状态码: {response.status}")
                    return
        except Exception as e:
            print(f"[{datetime.now()}] 会话创建异常: {e}")
            return
        
        # 发送流式诊断请求
        print(f"[{datetime.now()}] 发送流式诊断请求...")
        print("=" * 60)
        print("注意观察后端日志的输出时机:")
        print("- 如果实时：应该随着每个token生成立即打印日志")
        print("- 如果缓冲：会在所有token生成完毕后批量打印日志")
        print("=" * 60)
        
        stream_data = {
            "message": "帮我分析一下服务器CPU使用率过高的原因，请详细说明可能的原因和解决方案。",
            "message_type": "user",
            "context": {}
        }
        
        start_time = time.time()
        token_count = 0
        
        try:
            async with session.post(
                f"http://localhost:8001/api/v1/diagnosis/sessions/{session_id}/stream",
                json=stream_data,
                headers=headers
            ) as response:
                print(f"[{datetime.now()}] 流式响应开始，状态码: {response.status}")
                
                if response.status != 200:
                    error_text = await response.text()
                    print(f"[{datetime.now()}] 流式请求失败: {error_text}")
                    return
                
                async for line in response.content:
                    line_str = line.decode('utf-8').strip()
                    
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]  # 移除 'data: ' 前缀
                        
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
                                print(f"[{datetime.now()}] 收到第{token_count}个token (耗时{elapsed:.2f}s): '{token_content}...'")
                        except json.JSONDecodeError:
                            pass
                    
        except Exception as e:
            print(f"[{datetime.now()}] 流式请求异常: {e}")
        
        total_time = time.time() - start_time
        print(f"[{datetime.now()}] 测试完成，总耗时: {total_time:.2f}s，共收到{token_count}个token")

if __name__ == "__main__":
    asyncio.run(test_stream_diagnosis())