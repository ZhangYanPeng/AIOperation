#!/usr/bin/env python3
"""简单的流式测试"""
import asyncio
import httpx
import json

async def simple_stream_test():
    try:
        async with httpx.AsyncClient() as client:
            payload = {
                "model": "qwen2:7b",
                "prompt": "1+1=",
                "stream": True
            }
            
            print("开始流式测试...")
            response = await client.post('http://localhost:11434/api/generate', 
                                       json=payload, timeout=30.0)
            print(f'状态码: {response.status_code}')
            
            if response.status_code == 200:
                try:
                    count = 0
                    async for line in response.aiter_lines():
                        count += 1
                        if count > 10:  # 只处理前10行
                            print("强制停止测试")
                            break
                        print(f"第{count}行: {line}")
                        if line:
                            try:
                                data = json.loads(line)
                                print(f"  解析成功: {data}")
                                if data.get("done", False):
                                    print("完成标志收到")
                                    break
                            except:
                                print(f"  解析失败")
                except Exception as e:
                    print(f"流式处理错误: {e}")
            else:
                print(f"请求失败: {response.text}")
                
    except Exception as e:
        print(f'总体错误: {e}')

if __name__ == "__main__":
    asyncio.run(simple_stream_test())