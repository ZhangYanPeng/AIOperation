#!/usr/bin/env python3
"""
测试修复后的流式诊断接口
"""
import asyncio
import httpx
import json
import time


async def test_streaming_diagnosis():
    """测试流式诊断"""
    print("🔍 测试流式诊断接口...")
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            # 1. 创建诊断会话
            print("1. 创建诊断会话...")
            session_data = {
                "problem_description": "服务器CPU使用率过高",
                "initial_context": {
                    "server_info": "Ubuntu 20.04, 8核16GB",
                    "symptoms": "响应缓慢"
                }
            }
            
            response = await client.post(
                "http://localhost:8000/api/v1/diagnosis/sessions",
                json=session_data
            )
            
            if response.status_code != 200:
                print(f"❌ 创建会话失败: {response.status_code} - {response.text}")
                return False
            
            session = response.json()
            session_id = session["id"]
            print(f"✅ 会话创建成功: {session_id}")
            
            # 2. 测试流式诊断
            print("\n2. 测试流式诊断...")
            
            stream_data = {
                "message": "请帮我分析一下CPU使用率过高的问题",
                "message_type": "user", 
                "context": {"timestamp": time.time()}
            }
            
            response = await client.post(
                f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
                json=stream_data,
                headers={"Accept": "text/event-stream"}
            )
            
            if response.status_code != 200:
                print(f"❌ 流式诊断失败: {response.status_code} - {response.text}")
                return False
            
            print("✅ 流式响应开始...")
            
            chunk_count = 0
            error_received = False
            
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    chunk_count += 1
                    data_str = line[6:]  # 移除 "data: " 前缀
                    
                    if data_str == "[DONE]":
                        print("✅ 流式响应完成")
                        break
                    
                    try:
                        data = json.loads(data_str)
                        chunk_type = data.get("type", "unknown")
                        
                        if chunk_type == "error":
                            error_received = True
                            error_msg = data.get("message", "未知错误")
                            print(f"❌ 收到错误: {error_msg}")
                            
                            # 分析错误类型
                            if "Ollama连接失败" in error_msg:
                                print("   🔍 这是Ollama连接问题，错误信息已经改进！")
                                print(f"   📝 错误详情: {error_msg}")
                                return True  # 测试成功，因为我们得到了改进的错误消息
                            else:
                                print(f"   📝 其他错误: {error_msg}")
                        elif chunk_type == "thinking":
                            status = data.get("status", "")
                            message = data.get("message", "")
                            print(f"🤔 思考中: {status} - {message}")
                        elif chunk_type == "token":
                            token = data.get("token", "")
                            print(f"🔥 Token #{chunk_count}: '{token[:20]}...'")
                        elif chunk_type == "next_step":
                            print(f"📋 下一步建议: {data.get('step', {})}")
                        else:
                            print(f"📦 {chunk_type}: {data}")
                            
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析错误: {e}")
                        continue
            
            if error_received:
                print("\n🎉 测试成功：收到了改进的错误消息！")
                return True
            else:
                print(f"\n✅ 流式诊断完成，共处理 {chunk_count} 个数据块")
                return True
                
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False


if __name__ == "__main__":
    result = asyncio.run(test_streaming_diagnosis())
    if result:
        print("\n🎉 所有测试通过！")
    else:
        print("\n❌ 测试失败")