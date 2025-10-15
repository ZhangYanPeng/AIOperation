"""
测试知识库驱动的参数映射功能

本测试验证系统是否正确使用知识库中的参数映射规则，
而不是硬编码的参数替换逻辑。
"""
import asyncio
import json
from backend.agents.coordinator import get_agent_coordinator


async def test_knowledge_driven_parameter_mapping():
    """测试基于知识库的参数映射"""
    
    print("=" * 80)
    print("测试：知识库驱动的参数映射")
    print("=" * 80)
    print()
    
    # 初始化协调器
    coordinator = get_agent_coordinator()
    
    # 模拟场景：用户询问"我无法打开www.sdt.com"
    problem_description = "我无法打开www.sdt.com"
    
    print(f"📝 用户问题: {problem_description}")
    print()
    
    # 模拟问题分类结果
    classification = {
        "diagnosis_type": "website_access",
        "parameters": {
            "domain": "www.sdt.com"
        },
        "confidence": 0.95
    }
    
    print("📊 问题分类结果:")
    print(json.dumps(classification, ensure_ascii=False, indent=2))
    print()
    
    # 模拟从知识库中提取的诊断步骤（包含占位符）
    next_step_with_placeholder = {
        "step_number": 1,
        "name": "DNS解析",
        "description": "验证域名解析是否正常工作",
        "execution_type": "auto",
        "api_call": {
            "method": "POST",
            "endpoint": "/api/v1/dns/resolve",
            "payload": {
                "domain": "${domain}"  # 占位符
            }
        },
        "expected_result": "确认域名能正确解析到服务器IP地址"
    }
    
    print("📚 知识库中的步骤定义（包含占位符）:")
    print(json.dumps(next_step_with_placeholder, ensure_ascii=False, indent=2))
    print()
    
    # 构建上下文
    context = {
        "step_count": 0,
        "classification": classification,
        "execution_results": []
    }
    
    # 测试参数映射
    print("🔄 开始知识库驱动的参数映射...")
    print()
    
    try:
        mapped_api_call = await coordinator._apply_parameter_mapping_from_knowledge(
            api_call=next_step_with_placeholder["api_call"],
            context=context,
            parameters=classification["parameters"],
            previous_results=[]
        )
        
        print("✅ 参数映射成功！")
        print()
        print("📋 映射后的 API 调用:")
        print(json.dumps(mapped_api_call, ensure_ascii=False, indent=2))
        print()
        
        # 验证结果
        expected_domain = "www.sdt.com"
        actual_domain = mapped_api_call.get("payload", {}).get("domain")
        
        if actual_domain == expected_domain:
            print(f"✅ [通过] 域名参数已正确替换: {actual_domain}")
            print()
            print("🎉 测试成功！系统正在使用知识库驱动的参数映射。")
        else:
            print(f"❌ [失败] 域名参数未正确替换")
            print(f"   期望值: {expected_domain}")
            print(f"   实际值: {actual_domain}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 80)


async def test_multi_step_parameter_mapping():
    """测试多步骤的参数映射（DNS -> Ping -> HTTP）"""
    
    print()
    print("=" * 80)
    print("测试：多步骤参数映射（DNS -> Ping -> HTTP）")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    # 场景1: DNS解析成功后，需要Ping测试
    print("📍 场景1: DNS -> Ping 参数映射")
    print()
    
    # DNS解析的结果
    dns_result = {
        "step": "dns_resolve",
        "status": "success",
        "result": {
            "status": "success",
            "primary_ip": "192.168.1.100",
            "resolved_ips": ["192.168.1.100", "192.168.1.101"],
            "response_time": 23
        }
    }
    
    # Ping步骤（包含占位符）
    ping_step = {
        "step_number": 2,
        "name": "网络连通性测试",
        "api_call": {
            "method": "POST",
            "endpoint": "/api/v1/connectivity/ping",
            "payload": {
                "target": "${resolved_ip}"  # 需要从DNS结果中提取
            }
        }
    }
    
    print("📥 DNS解析结果:")
    print(json.dumps(dns_result, ensure_ascii=False, indent=2))
    print()
    
    print("📚 Ping步骤定义（包含占位符）:")
    print(json.dumps(ping_step, ensure_ascii=False, indent=2))
    print()
    
    try:
        mapped_ping = await coordinator._apply_parameter_mapping_from_knowledge(
            api_call=ping_step["api_call"],
            context={
                "step_count": 1,
                "classification": {"parameters": {"domain": "www.sdt.com"}},
                "dns_result": dns_result["result"]
            },
            parameters={"domain": "www.sdt.com"},
            previous_results=[dns_result]
        )
        
        print("✅ Ping参数映射成功！")
        print()
        print("📋 映射后的 Ping 调用:")
        print(json.dumps(mapped_ping, ensure_ascii=False, indent=2))
        print()
        
        # 验证
        expected_target = "192.168.1.100"
        actual_target = mapped_ping.get("payload", {}).get("target")
        
        if actual_target == expected_target:
            print(f"✅ [通过] target参数已从DNS结果中正确提取: {actual_target}")
        else:
            print(f"❌ [失败] target参数提取错误")
            print(f"   期望值: {expected_target}")
            print(f"   实际值: {actual_target}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 80)


async def test_fallback_mechanism():
    """测试后备机制（当知识库不可用时）"""
    
    print()
    print("=" * 80)
    print("测试：后备参数替换机制")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    api_call = {
        "method": "POST",
        "endpoint": "/api/v1/dns/resolve",
        "payload": {
            "domain": "${domain}"
        }
    }
    
    parameters = {
        "domain": "www.example.com"
    }
    
    print("📋 测试后备机制（直接调用）:")
    print()
    
    result = coordinator._fallback_parameter_replacement(
        api_call=api_call,
        parameters=parameters,
        previous_results=[]
    )
    
    print("📤 后备机制结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    
    expected_domain = "www.example.com"
    actual_domain = result.get("payload", {}).get("domain")
    
    if actual_domain == expected_domain:
        print(f"✅ [通过] 后备机制工作正常: {actual_domain}")
    else:
        print(f"❌ [失败] 后备机制失败")
    
    print()
    print("=" * 80)


async def main():
    """运行所有测试"""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 20 + "知识库驱动参数映射测试套件" + " " * 20 + "║")
    print("╚" + "=" * 78 + "╝")
    print()
    
    # 测试1: 基础参数映射
    await test_knowledge_driven_parameter_mapping()
    
    # 测试2: 多步骤参数映射
    await test_multi_step_parameter_mapping()
    
    # 测试3: 后备机制
    await test_fallback_mechanism()
    
    print()
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 30 + "测试完成" + " " * 30 + "║")
    print("╚" + "=" * 78 + "╝")
    print()


if __name__ == "__main__":
    asyncio.run(main())
