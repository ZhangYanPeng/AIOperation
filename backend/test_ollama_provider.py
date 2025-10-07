#!/usr/bin/env python3
"""直接测试OllamaProvider的流式生成"""

import asyncio
from app.services.llm.llm_service import OllamaProvider

async def test_ollama_provider():
    """测试OllamaProvider流式生成"""
    print("🔍 测试OllamaProvider流式生成...")
    
    try:
        provider = OllamaProvider()
        print(f"✅ 提供者创建成功")
        
        print("📞 调用流式生成...")
        token_count = 0
        import time
        start_time = time.time()
        
        async for chunk in provider.stream_generate(
            prompt="请简单说一下什么是Python",
            model="qwen2:7b"
        ):
            token_count += 1
            elapsed = time.time() - start_time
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
    asyncio.run(test_ollama_provider())