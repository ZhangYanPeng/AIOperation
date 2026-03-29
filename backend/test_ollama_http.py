#!/usr/bin/env python3
"""直接测试Ollama HTTP流式响应"""

import asyncio
import httpx
import json

async def test_ollama_http():
    """直接测试Ollama HTTP接口"""
    print("🔍 测试Ollama HTTP流式接口...")
    
    payload = {
        "model": "qwen2:7b",
        "prompt": "请简单说一下Python是什么",
        "stream": True,
        "options": {
            "temperature": 0.7
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("📞 发送HTTP请求...")
            async with client.stream('POST', 'http://localhost:11434/api/generate', json=payload) as response:
                print(f"📊 响应状态: {response.status_code}")
                
                if response.status_code == 200:
                    chunk_count = 0
                    start_time = asyncio.get_event_loop().time()
                    
                    async for line in response.aiter_lines():
                        if line:
                            chunk_count += 1
                            elapsed = asyncio.get_event_loop().time() - start_time
                            
                            try:
                                data = json.loads(line)
                                response_chunk = data.get("response", "")
                                done = data.get("done", False)
                                
                                print(f"📝 Chunk #{chunk_count} ({elapsed:.2f}s): '{response_chunk[:20]}...' done={done}")
                                
                                if done:
                                    print("✅ 流式响应完成")
                                    break
                                    
                                # 限制输出
                                if chunk_count > 30:
                                    print("⚠️ 达到输出限制")
                                    break
                                    
                            except json.JSONDecodeError as e:
                                print(f"❌ JSON解析失败: {e}")
                    
                    print(f"✅ 测试完成，共 {chunk_count} chunks")
                else:
                    print(f"❌ HTTP请求失败: {response.status_code}")
                    print(f"响应内容: {await response.aread()}")
                    
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ollama_http())