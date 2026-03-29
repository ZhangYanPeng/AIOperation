#!/usr/bin/env python3
"""直接测试Ollama连接和流式响应"""

import requests
import json
import time
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.services.llm.ollama_client import get_ollama_client
from app.services.llm.llm_service import get_llm_service

async def test_ollama_direct():
    """直接测试Ollama客户端"""
    print("🔍 1. 测试Ollama客户端连接...")
    
    try:
        client = await get_ollama_client()
        print(f"✅ Ollama客户端创建成功: {client}")
        
        # 测试简单生成
        print("\n🔍 2. 测试简单文本生成...")
        result = await client.generate(
            prompt="请说hello world",
            model="qwen2:7b",
            stream=False
        )
        print(f"✅ 非流式生成结果: {result}")
        
        # 测试流式生成
        print("\n🔍 3. 测试流式文本生成...")
        token_count = 0
        try:
            result = await client.generate(
                prompt="请简单介绍一下Python编程语言",
                model="qwen2:7b",
                stream=True
            )
            print(f"📦 流式结果类型: {type(result)}")
            
            async for chunk in result["response"]:
                token_count += 1
                print(f"📝 Token #{token_count}: '{chunk[:20]}...'")
                
                # 限制输出防止过多
                if token_count > 20:
                    print("⚠️ 限制输出，停止接收")
                    break
                    
        except Exception as e:
            print(f"❌ 流式生成失败: {e}")
            
    except Exception as e:
        print(f"❌ Ollama客户端测试失败: {e}")
        import traceback
        traceback.print_exc()

async def test_llm_service():
    """测试LLM服务"""
    print("\n🔍 4. 测试LLM服务...")
    
    try:
        llm_service = get_llm_service()
        print(f"✅ LLM服务创建成功: {llm_service}")
        
        # 测试流式诊断
        print("\n🔍 5. 测试流式诊断...")
        token_count = 0
        try:
            async for chunk in llm_service.stream_diagnose_problem(
                problem_description="服务器响应很慢，请帮我分析一下原因",
                context={"timestamp": time.time()}
            ):
                token_count += 1
                print(f"📝 诊断Token #{token_count}: '{chunk[:20]}...'")
                
                # 限制输出
                if token_count > 30:
                    print("⚠️ 限制输出，停止接收")
                    break
                    
        except Exception as e:
            print(f"❌ 流式诊断失败: {e}")
            import traceback
            traceback.print_exc()
            
    except Exception as e:
        print(f"❌ LLM服务测试失败: {e}")
        import traceback
        traceback.print_exc()

async def main():
    """主函数"""
    print("🚀 开始测试Ollama和LLM服务...")
    
    await test_ollama_direct()
    await test_llm_service()
    
    print("\n✅ 测试完成")

if __name__ == "__main__":
    asyncio.run(main())