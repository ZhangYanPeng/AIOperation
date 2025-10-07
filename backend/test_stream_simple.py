#!/usr/bin/env python3
"""简单测试流式LLM调用"""

import asyncio
from app.services.llm.llm_service import get_llm_service

async def test_stream():
    """测试流式调用"""
    print("🔍 测试LLM流式诊断...")
    
    try:
        llm_service = get_llm_service()
        print(f"✅ LLM服务创建成功")
        
        token_count = 0
        start_time = asyncio.get_event_loop().time()
        
        async for chunk in llm_service.stream_diagnose_problem(
            problem_description="服务器响应很慢，请帮我分析一下原因",
            context={"test": True}
        ):
            token_count += 1
            elapsed = asyncio.get_event_loop().time() - start_time
            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{chunk[:30]}...'")
            
            # 限制输出
            if token_count > 50:
                print("⚠️ 达到输出限制，停止")
                break
                
        print(f"✅ 流式测试完成，共 {token_count} tokens")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_stream())