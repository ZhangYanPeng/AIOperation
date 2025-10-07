#!/usr/bin/env python3
"""
诊断系统测试脚本
用于测试智能体和LLM服务是否正常工作
"""
import asyncio
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.llm.llm_service import get_llm_service
from app.services.llm.ollama_client import get_ollama_client
from agents.coordinator import get_agent_coordinator
from app.core.logging import get_logger

logger = get_logger(__name__)


async def test_ollama_connection():
    """测试Ollama连接"""
    print("🔍 测试Ollama连接...")
    try:
        client = await get_ollama_client()
        health = await client.health_check()
        if health:
            print("✅ Ollama连接正常")
            return True
        else:
            print("❌ Ollama连接失败")
            return False
    except Exception as e:
        print(f"❌ Ollama连接异常: {e}")
        return False


async def test_llm_service():
    """测试LLM服务"""
    print("🔍 测试LLM服务...")
    try:
        llm_service = get_llm_service()
        # 测试诊断问题
        result = await llm_service.diagnose_problem("测试问题：服务器响应缓慢")
        print(f"✅ LLM服务正常，响应: {result[:50]}...")
        return True
    except Exception as e:
        print(f"❌ LLM服务异常: {e}")
        return False


async def test_stream_llm():
    """测试LLM流式生成"""
    print("🔍 测试LLM流式生成...")
    try:
        llm_service = get_llm_service()
        chunks = []
        async for chunk in llm_service.stream_diagnose_problem("请简单说明什么是运维监控"):
            chunks.append(chunk)
            if len(chunks) >= 5:  # 只测试前5个chunk
                break
        
        if chunks:
            print(f"✅ LLM流式生成正常，收到 {len(chunks)} 个token")
            return True
        else:
            print("❌ LLM流式生成无响应")
            return False
    except Exception as e:
        print(f"❌ LLM流式生成异常: {e}")
        return False


async def test_agent_coordinator():
    """测试智能体协调器"""
    print("🔍 测试智能体协调器...")
    try:
        coordinator = get_agent_coordinator()
        print(f"✅ 智能体协调器初始化成功，智能体数量: {len(coordinator.agents)}")
        
        # 测试诊断智能体
        diagnosis_agent = coordinator.agents.get("diagnosis_agent")
        if diagnosis_agent:
            print("✅ 诊断智能体已加载")
            return True
        else:
            print("❌ 诊断智能体未找到")
            return False
    except Exception as e:
        print(f"❌ 智能体协调器异常: {e}")
        return False


async def test_stream_diagnosis():
    """测试流式诊断"""
    print("🔍 测试流式诊断...")
    try:
        coordinator = get_agent_coordinator()
        chunks = []
        async for chunk in coordinator.stream_process_user_message(
            session_id="test_session",
            user_message="服务器CPU使用率过高",
            message_type="diagnosis_request"
        ):
            chunks.append(chunk)
            print(f"📨 收到消息: {chunk.get('type', 'unknown')}")
            if len(chunks) >= 10:  # 限制测试数量
                break
        
        if chunks:
            print(f"✅ 流式诊断正常，收到 {len(chunks)} 个消息")
            return True
        else:
            print("❌ 流式诊断无响应")
            return False
    except Exception as e:
        print(f"❌ 流式诊断异常: {e}")
        return False


async def main():
    """主测试函数"""
    print("🚀 开始诊断系统测试\n")
    
    tests = [
        ("Ollama连接", test_ollama_connection),
        ("LLM服务", test_llm_service),
        ("LLM流式生成", test_stream_llm),
        ("智能体协调器", test_agent_coordinator),
        ("流式诊断", test_stream_diagnosis),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ 测试 {test_name} 执行失败: {e}")
            results.append((test_name, False))
        print()
    
    # 总结
    print("📊 测试结果总结:")
    success_count = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
        if result:
            success_count += 1
    
    print(f"\n🎯 总计: {success_count}/{len(results)} 个测试通过")
    
    if success_count == len(results):
        print("🎉 所有测试通过！系统正常工作")
    else:
        print("⚠️  部分测试失败，请检查相关服务")


if __name__ == "__main__":
    asyncio.run(main())