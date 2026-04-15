#!/usr/bin/env python3
"""
测试诊断API是否正确调用Ollama模型
"""

import asyncio
import httpx
import json

async def test_diagnosis_stream():
    """测试流式诊断API"""
    print("🧪 开始测试真实Ollama诊断API...")
    
    try:
        # 1. 创建会话
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("📝 创建诊断会话...")
            create_response = await client.post(
                "http://localhost:8000/api/v1/diagnosis/sessions",
                json={
                    "problem_description": "服务器无法访问外网，网络连接异常"
                }
            )
            
            if create_response.status_code == 200:
                session = create_response.json()
                session_id = session["id"]
                print(f"✅ 会话创建成功: {session_id}")
            else:
                print(f"❌ 会话创建失败: {create_response.status_code}")
                return
            
            # 2. 测试流式诊断
            print("🚀 开始流式诊断...")
            stream_response = await client.post(
                f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
                json={
                    "message": "服务器IP 192.168.1.100无法ping通外网，怀疑是网络配置问题",
                    "message_type": "user"
                },
                headers={
                    "Accept": "text/event-stream"
                }
            )
            
            if stream_response.status_code == 200:
                print("✅ 流式响应开始...")
                token_count = 0
                
                async for line in stream_response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]  # 移除 "data: " 前缀
                        
                        if data_str == "[DONE]":
                            print("\n🏁 流式响应完成")
                            break
                            
                        try:
                            data = json.loads(data_str)
                            event_type = data.get("type", "unknown")
                            
                            if event_type == "thinking":
                                print(f"🤔 {data.get('message', '')}")
                            elif event_type == "token":
                                token = data.get("token", "")
                                token_count += 1
                                print(token, end="", flush=True)
                            elif event_type == "complete":
                                print(f"\n✅ 诊断完成! 模型: {data.get('model', 'unknown')}, Tokens: {data.get('total_tokens', 0)}")
                            elif event_type == "error":
                                print(f"\n❌ 错误: {data.get('message', '')}")
                            
                        except json.JSONDecodeError:
                            print(f"⚠️ 解析失败: {data_str}")
                
                print(f"\n📊 总计接收到 {token_count} 个tokens")
                
            else:
                print(f"❌ 流式请求失败: {stream_response.status_code}")
                print(f"响应内容: {stream_response.text}")
    
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_diagnosis_stream())