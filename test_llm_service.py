#!/usr/bin/env python3
"""测试我们的LLM服务"""
import asyncio
import sys
import os

# 添加backend目录到Python路径
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_path)
print(f"Added to path: {backend_path}")

try:
    from app.services.llm.llm_service import get_llm_service
except ImportError as e:
    print(f"Import error: {e}")
    print(f"Current working directory: {os.getcwd()}")
    print(f"Python path: {sys.path[:3]}")
    sys.exit(1)

async def test_llm_service():
    try:
        print("初始化LLM服务...")
        llm_service = get_llm_service()
        
        print("测试流式诊断...")
        problem = "服务器响应很慢"
        
        token_count = 0
        async for token in llm_service.stream_diagnose_problem(problem):
            token_count += 1
            if token_count <= 10:
                print(f"Token {token_count}: {repr(token)}")
            elif token_count == 11:
                print("...")
            
            if token_count >= 50:  # 限制token数量
                print(f"测试完成，收到 {token_count} 个token")
                break
                
        print(f"流式诊断测试完成，总共 {token_count} 个token")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm_service())