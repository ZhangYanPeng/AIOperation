#!/usr/bin/env python3
"""测试Ollama连接"""
import asyncio
import httpx

async def test_ollama():
    try:
        async with httpx.AsyncClient() as client:
            # 测试健康检查
            response = await client.get('http://localhost:11434/api/tags', timeout=10.0)
            print(f'健康检查状态: {response.status_code}')
            print(f'可用模型: {response.text[:200]}')
            
            # 测试简单生成
            generate_payload = {
                "model": "qwen2:7b",
                "prompt": "hello",
                "stream": False
            }
            
            response = await client.post('http://localhost:11434/api/generate', 
                                       json=generate_payload, timeout=30.0)
            print(f'生成测试状态: {response.status_code}')
            if response.status_code == 200:
                data = response.json()
                print(f'生成结果: {data.get("response", "")[:100]}')
            else:
                print(f'生成错误: {response.text}')
                
            # 测试流式生成
            print("\n测试流式生成...")
            stream_payload = {
                "model": "qwen2:7b",
                "prompt": "你好，请简单介绍一下Linux系统的基本用法",
                "stream": True
            }
            
            response = await client.post('http://localhost:11434/api/generate', 
                                       json=stream_payload, timeout=60.0)
            print(f'流式生成状态: {response.status_code}')
            if response.status_code == 200:
                token_count = 0
                async for line in response.aiter_lines():
                    if line:
                        try:
                            import json
                            data = json.loads(line)
                            if "response" in data:
                                token_count += 1
                                if token_count <= 5:  # 只显示前5个token
                                    print(f'Token {token_count}: {repr(data["response"])}')
                                elif token_count == 6:
                                    print('...')
                            if data.get("done", False):
                                print(f'流式完成，总共{token_count}个token')
                                break
                        except Exception as e:
                            print(f'解析错误: {e}, 行: {line}')
            else:
                print(f'流式错误: {response.text}')
                
    except Exception as e:
        print(f'连接失败: {e}')

if __name__ == "__main__":
    asyncio.run(test_ollama())