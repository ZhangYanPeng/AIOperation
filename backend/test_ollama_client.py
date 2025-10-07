#!/usr/bin/env python3
"""直接测试OllamaClient的流式生成"""

import asyncio
from app.services.llm.ollama_client import get_ollama_client

async def test_ollama_client():
    """测试OllamaClient流式生成"""
    print("🔍 测试OllamaClient流式生成...")
    
    try:
        client = await get_ollama_client()
        print(f"✅ 客户端创建成功")
        
        print("📞 调用流式生成...")
        result = await client.generate(
            prompt="请简单说一下什么是Python",
            model="qwen2:7b",
            stream=True
        )
        
        print(f"📦 生成结果类型: {type(result)}")
        print(f"📦 生成结果键: {result.keys()}")
        print(f"📦 response类型: {type(result['response'])}")
        
        token_count = 0
        start_time = asyncio.get_event_loop().time()
        
        print("🔄 开始迭代响应...")
        async for chunk in result["response"]:
            token_count += 1
            elapsed = asyncio.get_event_loop().time() - start_time
            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{chunk[:20]}...'")
            
            # 限制输出
            if token_count > 20:
                print("⚠️ 达到输出限制")
                break
                
        print(f"✅ 测试完成，共 {token_count} tokens")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ollama_client())