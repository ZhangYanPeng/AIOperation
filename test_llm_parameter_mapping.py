"""
测试基于LLM的知识库驱动参数映射功能

验证:
1. LLM能否正确读取知识库
2. LLM能否根据知识库规则进行参数映射
3. 参数映射是否能正确处理嵌套的执行结果
"""
import asyncio
import json
from backend.agents.coordinator import get_agent_coordinator


async def test_llm_parameter_mapping_dns():
    """测试DNS步骤的参数映射"""
    
    print("=" * 80)
    print("测试1: DNS解析步骤的参数映射")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    # 模拟第一步DNS解析(包含占位符)
    api_call = {
        "method": "POST",
        "endpoint": "/api/v1/dns/resolve",
        "payload": {
            "domain": "${domain}"
        }
    }
    
    # 用户提供的参数
    parameters = {
        "domain": "www.example.com"
    }
    
    # 上下文(第一步没有previous_results)
    context = {
        "step_count": 0,
        "classification": {
            "diagnosis_type": "website_access",
            "parameters": parameters
        }
    }
    
    print("📋 输入:")
    print(f"  api_call: {json.dumps(api_call, ensure_ascii=False)}")
    print(f"  parameters: {json.dumps(parameters, ensure_ascii=False)}")
    print()
    
    # 执行参数映射
    result = await coordinator._apply_parameter_mapping_from_knowledge(
        api_call=api_call,
        context=context,
        parameters=parameters,
        previous_results=[]
    )
    
    print("📤 输出:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    
    # 验证
    expected_domain = "www.example.com"
    actual_domain = result.get("payload", {}).get("domain")
    
    if actual_domain == expected_domain:
        print(f"✅ [通过] 域名参数已正确替换: {actual_domain}")
    else:
        print(f"❌ [失败] 域名参数替换错误")
        print(f"   期望值: {expected_domain}")
        print(f"   实际值: {actual_domain}")
    
    print()
    print("=" * 80)
    print()
    
    return actual_domain == expected_domain


async def test_llm_parameter_mapping_ping():
    """测试Ping步骤的参数映射(从DNS结果中提取)"""
    
    print("=" * 80)
    print("测试2: Ping测试步骤的参数映射(从DNS结果提取)")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    # 模拟第二步Ping测试(包含占位符)
    api_call = {
        "method": "POST",
        "endpoint": "/api/v1/ping/test",
        "payload": {
            "target": "${resolved_ip}",
            "count": 4
        }
    }
    
    # 用户参数
    parameters = {
        "domain": "www.example.com"
    }
    
    # 上一步DNS解析的结果
    dns_result = {
        "step": "dns_resolve",
        "status": "success",
        "result": {
            "status": "success",
            "domain": "www.example.com",
            "primary_ip": "93.184.216.34",
            "resolved_ips": ["93.184.216.34", "93.184.216.35"],
            "response_time": 45
        }
    }
    
    # 上下文
    context = {
        "step_count": 1,
        "classification": {
            "diagnosis_type": "website_access",
            "parameters": parameters
        },
        "execution_results": [dns_result],
        "dns_result": dns_result["result"]
    }
    
    print("📋 输入:")
    print(f"  api_call: {json.dumps(api_call, ensure_ascii=False)}")
    print(f"  DNS结果: {json.dumps(dns_result['result'], ensure_ascii=False)}")
    print()
    
    # 执行参数映射
    result = await coordinator._apply_parameter_mapping_from_knowledge(
        api_call=api_call,
        context=context,
        parameters=parameters,
        previous_results=[dns_result]
    )
    
    print("📤 输出:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    
    # 验证
    expected_target = "93.184.216.34"
    actual_target = result.get("payload", {}).get("target")
    
    if actual_target == expected_target:
        print(f"✅ [通过] target参数已从DNS结果中正确提取: {actual_target}")
    else:
        print(f"❌ [失败] target参数提取错误")
        print(f"   期望值: {expected_target}")
        print(f"   实际值: {actual_target}")
    
    print()
    print("=" * 80)
    print()
    
    return actual_target == expected_target


async def test_llm_parameter_mapping_http():
    """测试HTTP检查步骤的参数映射"""
    
    print("=" * 80)
    print("测试3: HTTP检查步骤的参数映射")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    # 模拟第三步HTTP检查(包含占位符)
    api_call = {
        "method": "POST",
        "endpoint": "/api/v1/http/check",
        "payload": {
            "url": "http://${domain}",
            "timeout": 10
        }
    }
    
    # 用户参数
    parameters = {
        "domain": "www.example.com"
    }
    
    # 之前的执行结果
    dns_result = {
        "step": "dns_resolve",
        "result": {
            "primary_ip": "93.184.216.34"
        }
    }
    
    ping_result = {
        "step": "ping_test",
        "result": {
            "target": "93.184.216.34",
            "status": "reachable"
        }
    }
    
    # 上下文
    context = {
        "step_count": 2,
        "classification": {
            "diagnosis_type": "website_access",
            "parameters": parameters
        },
        "execution_results": [dns_result, ping_result]
    }
    
    print("📋 输入:")
    print(f"  api_call: {json.dumps(api_call, ensure_ascii=False)}")
    print(f"  parameters: {json.dumps(parameters, ensure_ascii=False)}")
    print()
    
    # 执行参数映射
    result = await coordinator._apply_parameter_mapping_from_knowledge(
        api_call=api_call,
        context=context,
        parameters=parameters,
        previous_results=[dns_result, ping_result]
    )
    
    print("📤 输出:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    
    # 验证
    expected_url = "http://www.example.com"
    actual_url = result.get("payload", {}).get("url")
    
    if actual_url == expected_url:
        print(f"✅ [通过] URL参数已正确替换: {actual_url}")
    else:
        print(f"❌ [失败] URL参数替换错误")
        print(f"   期望值: {expected_url}")
        print(f"   实际值: {actual_url}")
    
    print()
    print("=" * 80)
    print()
    
    return actual_url == expected_url


async def main():
    """运行所有测试"""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 15 + "基于LLM的知识库驱动参数映射测试" + " " * 15 + "║")
    print("╚" + "=" * 78 + "╝")
    print()
    
    print("⚠️ 注意: 此测试需要后端LLM服务(Ollama)正常运行")
    print()
    
    results = []
    
    # 测试1: DNS参数映射
    try:
        result1 = await test_llm_parameter_mapping_dns()
        results.append(("DNS参数映射", result1))
    except Exception as e:
        print(f"❌ DNS参数映射测试失败: {e}")
        import traceback
        traceback.print_exc()
        results.append(("DNS参数映射", False))
    
    # 测试2: Ping参数映射
    try:
        result2 = await test_llm_parameter_mapping_ping()
        results.append(("Ping参数映射", result2))
    except Exception as e:
        print(f"❌ Ping参数映射测试失败: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Ping参数映射", False))
    
    # 测试3: HTTP参数映射
    try:
        result3 = await test_llm_parameter_mapping_http()
        results.append(("HTTP参数映射", result3))
    except Exception as e:
        print(f"❌ HTTP参数映射测试失败: {e}")
        import traceback
        traceback.print_exc()
        results.append(("HTTP参数映射", False))
    
    # 总结
    print()
    print("=" * 80)
    print("测试总结")
    print("=" * 80)
    print()
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {test_name}")
    
    print()
    print(f"总计: {passed}/{total} 通过")
    print()
    
    if passed == total:
        print("🎉 所有测试通过！知识库驱动的参数映射功能正常工作！")
    else:
        print("⚠️ 部分测试失败，请检查LLM服务或知识库配置")
    
    print()


if __name__ == "__main__":
    asyncio.run(main())
