#!/usr/bin/env python3
"""
临时脚本：修复ReadTimeout超时问题的快速解决方案
"""
import sys
import os
import json

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import httpx
from app.services.llm.ollama_client import get_ollama_client
from app.core.logging import get_logger

logger = get_logger(__name__)


async def test_extended_timeout():
    """测试延长超时配置"""
    print("🔍 测试延长超时配置...")
    
    try:
        # 使用自定义的超时配置创建客户端
        client = httpx.AsyncClient(
            base_url="http://localhost:11434",
            timeout=httpx.Timeout(
                timeout=300.0,  # 总超时5分钟
                read=600.0,     # 读取超时10分钟
                connect=30.0    # 连接超时30秒
            )
        )
        
        print("✅ 超时配置设置成功")
        
        # 测试基本连接
        response = await client.get("/api/tags")
        print(f"📊 健康检查状态: {response.status_code}")
        
        # 测试简单生成（非流式）
        payload = {
            "model": "qwen2:7b",
            "prompt": "请简单说一句问候语",
            "stream": False
        }
        
        print("🔄 测试非流式生成...")
        response = await client.post("/api/generate", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            result = data.get("response", "")
            print(f"✅ 非流式生成成功: {result[:50]}...")
        else:
            print(f"❌ 非流式生成失败: {response.status_code}")
        
        # 测试流式生成
        print("\n🔄 测试流式生成（延长超时）...")
        payload["stream"] = True
        
        response = await client.post("/api/generate", json=payload)
        
        if response.status_code == 200:
            chunk_count = 0
            start_time = asyncio.get_event_loop().time()
            
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        chunk = data.get("response", "")
                        if chunk:
                            chunk_count += 1
                            elapsed = asyncio.get_event_loop().time() - start_time
                            print(f"📝 Token #{chunk_count} ({elapsed:.2f}s): '{chunk[:10]}...'")
                            
                            # 限制输出防止过多
                            if chunk_count >= 10:
                                print("⏸️ 限制输出，测试完成")
                                break
                                
                        if data.get("done", False):
                            print("✅ 流式生成完成")
                            break
                    except json.JSONDecodeError:
                        continue
            
            total_time = asyncio.get_event_loop().time() - start_time
            print(f"📊 总耗时: {total_time:.2f}s, 接收到 {chunk_count} 个token")
        else:
            print(f"❌ 流式生成失败: {response.status_code}")
        
        await client.aclose()
        print("✅ 超时测试完成")
        
    except asyncio.TimeoutError:
        print("❌ 仍然超时，需要进一步调整")
    except Exception as e:
        print(f"❌ 测试失败: {e}")


async def apply_timeout_fix():
    """应用超时修复"""
    print("🔧 应用ReadTimeout修复...")
    
    # 1. 更新配置文件
    config_updates = """
# 添加到配置文件以解决ReadTimeout问题
OLLAMA_TIMEOUT = 300          # 总超时5分钟
OLLAMA_READ_TIMEOUT = 600     # 读取超时10分钟  
OLLAMA_CONNECT_TIMEOUT = 30   # 连接超时30秒
"""
    
    print("📝 建议的配置更新:")
    print(config_updates)
    
    # 2. 测试当前Ollama客户端
    try:
        client = await get_ollama_client()
        health = await client.health_check()
        if health:
            print("✅ Ollama客户端连接正常")
        else:
            print("❌ Ollama客户端连接失败")
    except Exception as e:
        print(f"❌ Ollama客户端测试失败: {e}")
    
    print("\n🎯 修复建议:")
    print("1. 增加前端请求超时时间（从30秒到5分钟）")
    print("2. 增加后端HTTP客户端超时配置")
    print("3. 改进错误处理，区分不同类型的超时")
    print("4. 添加重试机制和用户友好的错误提示")


if __name__ == "__main__":
    print("🚀 开始ReadTimeout修复测试\n")
    
    asyncio.run(test_extended_timeout())
    print("\n" + "="*50)
    asyncio.run(apply_timeout_fix())