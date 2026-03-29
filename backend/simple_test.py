import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.llm.ollama_client import get_ollama_client

async def test():
    try:
        client = await get_ollama_client()
        health = await client.health_check()
        print(f"Ollama health: {health}")
        if health:
            # 测试简单生成
            result = await client.generate(
                prompt="测试连接",
                model="qwen2:7b"
            )
            print(f"Generate result: {result.get('response', '')[:100]}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())