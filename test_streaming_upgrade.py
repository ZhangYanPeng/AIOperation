#!/usr/bin/env python3
"""
测试基于requests的流式输出功能
验证新的流式客户端是否解决了httpx兼容性问题
"""
import asyncio
import sys
import time
from pathlib import Path
import traceback

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "backend"))

async def test_requests_streaming_client():
    """测试requests流式客户端"""
    print("🚀 测试基于requests的流式客户端")
    
    try:
        from backend.app.services.llm.streaming_client import get_requests_ollama_client
        
        client = await get_requests_ollama_client()
        
        # 健康检查
        print("🏥 执行健康检查...")
        is_healthy = await client.health_check()
        print(f"健康状态: {'✅ 正常' if is_healthy else '❌ 异常'}")
        
        if not is_healthy:
            print("⚠️ Ollama服务不可用，请确保Ollama服务正在运行")
            return False
        
        # 测试流式生成
        print("\n🔄 测试requests流式生成...")
        prompt = "请简单介绍一下人工智能的发展历程"
        
        start_time = time.time()
        token_count = 0
        
        async for chunk in client.stream_generate(
            prompt=prompt,
            model="qwen2:7b",
            temperature=0.7,
            max_tokens=200
        ):
            token_count += 1
            elapsed = time.time() - start_time
            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{chunk}'", end='', flush=True)
        
        elapsed = time.time() - start_time
        print(f"\n✅ requests流式生成完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
        return True
        
    except Exception as e:
        print(f"❌ requests流式客户端测试失败: {e}")
        traceback.print_exc()
        return False


async def test_llm_service_streaming():
    """测试LLM服务的流式功能"""
    print("\n🚀 测试LLM服务的流式功能")
    
    try:
        from backend.app.services.llm.llm_service import get_llm_service
        
        # 使用requests流式客户端
        llm_service = get_llm_service(use_requests=True)
        
        # 测试流式诊断
        print("🔄 测试流式诊断功能...")
        problem = "我的服务器CPU使用率一直很高，如何排查问题？"
        
        start_time = time.time()
        token_count = 0
        
        async for chunk in llm_service.stream_diagnose_problem(
            problem_description=problem,
            model="qwen2:7b"
        ):
            token_count += 1
            elapsed = time.time() - start_time
            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{chunk}'", end='', flush=True)
        
        elapsed = time.time() - start_time
        print(f"\n✅ LLM服务流式诊断完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
        return True
        
    except Exception as e:
        print(f"❌ LLM服务流式测试失败: {e}")
        traceback.print_exc()
        return False


async def test_fallback_to_httpx():
    """测试回退到httpx的功能"""
    print("\n🚀 测试回退到httpx的功能")
    
    try:
        from backend.app.services.llm.llm_service import get_llm_service
        
        # 强制使用httpx客户端
        llm_service = get_llm_service(use_requests=False)
        
        print("🔄 测试httpx流式生成...")
        problem = "简单测试httpx流式输出"
        
        start_time = time.time()
        token_count = 0
        
        async for chunk in llm_service.stream_diagnose_problem(
            problem_description=problem,
            model="qwen2:7b"
        ):
            token_count += 1
            elapsed = time.time() - start_time
            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{chunk}'", end='', flush=True)
            
            # 限制输出避免过长
            if token_count >= 50:
                print(f"\n⏹️ 限制输出，已接收{token_count}个token")
                break
        
        elapsed = time.time() - start_time
        print(f"\n✅ httpx回退功能正常，总共{token_count}个token，耗时{elapsed:.2f}秒")
        return True
        
    except Exception as e:
        print(f"❌ httpx回退测试失败: {e}")
        traceback.print_exc()
        return False


async def test_performance_comparison():
    """性能对比测试"""
    print("\n🚀 性能对比测试: requests vs httpx")
    
    test_prompt = "简单介绍一下Python编程语言"
    max_tokens = 100
    
    # 测试requests
    print("\n📊 测试requests流式客户端性能...")
    try:
        from backend.app.services.llm.llm_service import get_llm_service
        
        llm_service_requests = get_llm_service(use_requests=True)
        
        start_time = time.time()
        requests_tokens = 0
        
        async for chunk in llm_service_requests.stream_diagnose_problem(
            problem_description=test_prompt,
            model="qwen2:7b"
        ):
            requests_tokens += 1
            if requests_tokens >= max_tokens:
                break
        
        requests_time = time.time() - start_time
        print(f"✅ requests: {requests_tokens}个token，耗时{requests_time:.2f}秒，平均{requests_time/requests_tokens:.3f}秒/token")
        
        # 等待一下再测试httpx
        await asyncio.sleep(2)
        
        # 测试httpx
        print("\n📊 测试httpx客户端性能...")
        llm_service_httpx = get_llm_service(use_requests=False)
        
        start_time = time.time()
        httpx_tokens = 0
        
        async for chunk in llm_service_httpx.stream_diagnose_problem(
            problem_description=test_prompt,
            model="qwen2:7b"
        ):
            httpx_tokens += 1
            if httpx_tokens >= max_tokens:
                break
        
        httpx_time = time.time() - start_time
        print(f"✅ httpx: {httpx_tokens}个token，耗时{httpx_time:.2f}秒，平均{httpx_time/httpx_tokens:.3f}秒/token")
        
        # 性能比较
        if requests_time < httpx_time:
            improvement = ((httpx_time - requests_time) / httpx_time) * 100
            print(f"🎯 requests客户端性能提升: {improvement:.1f}%")
        else:
            degradation = ((requests_time - httpx_time) / requests_time) * 100
            print(f"⚠️ requests客户端性能下降: {degradation:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能对比测试失败: {e}")
        traceback.print_exc()
        return False


async def main():
    """主测试函数"""
    print("🔬 开始流式输出功能测试")
    print("=" * 60)
    
    test_results = []
    
    # 基础功能测试
    test_results.append(("requests流式客户端", await test_requests_streaming_client()))
    
    # LLM服务测试
    test_results.append(("LLM服务流式功能", await test_llm_service_streaming()))
    
    # 回退功能测试
    test_results.append(("httpx回退功能", await test_fallback_to_httpx()))
    
    # 性能对比测试
    test_results.append(("性能对比测试", await test_performance_comparison()))
    
    # 输出测试结果
    print("\n" + "=" * 60)
    print("🎯 测试结果总结:")
    
    passed = 0
    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n📊 总体结果: {passed}/{len(test_results)} 测试通过")
    
    if passed == len(test_results):
        print("🎉 所有测试通过！requests流式输出功能已成功集成")
    else:
        print("⚠️ 部分测试失败，请检查相关配置和服务状态")
    
    return passed == len(test_results)


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
        sys.exit(130)
    except Exception as e:
        print(f"\n💥 测试过程中发生未预期错误: {e}")
        traceback.print_exc()
        sys.exit(1)