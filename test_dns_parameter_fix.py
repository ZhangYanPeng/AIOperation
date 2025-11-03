"""
测试DNS解析参数替换修复
验证 ${domain} 占位符是否正确替换为实际域名
"""
import asyncio
import sys
import os
import json


async def test_dns_parameter_replacement():
    """测试DNS参数替换"""
    print("\n" + "="*80)
    print("测试DNS解析参数替换修复")
    print("="*80 + "\n")
    
    # 模拟问题分类结果
    classification = {
        "diagnosis_type": "website_access",
        "parameters": {
            "domain": "www.sdt.com"  # 实际域名
        }
    }
    
    # 模拟从知识库提取的步骤信息（包含占位符）
    next_step_info = {
        "step_number": 1,
        "name": "DNS解析检查",
        "description": "验证域名解析是否正常工作",
        "execution_type": "auto",
        "api_call": {
            "method": "POST",
            "endpoint": "/api/v1/dns/resolve",
            "payload": {
                "domain": "${domain}"  # 占位符
            }
        },
        "expected_result": "返回域名对应的IP地址",
        "source_doc": "web_site_diagnosis_example.md"
    }
    
    print("原始步骤信息（包含占位符）:")
    print(f"  api_call.payload: {next_step_info['api_call']['payload']}")
    print()
    
    # 模拟coordinator中的参数替换逻辑
    parameters = classification.get("parameters", {})
    api_call = next_step_info.get("api_call", {})
    
    if api_call:
        # 注意：api_call结构中参数在payload字段，不是parameters字段
        api_payload = api_call.get("payload", {})
        # 替换域名参数
        if "domain" in parameters:
            for key, value in api_payload.items():
                if isinstance(value, str) and "${domain}" in value:
                    api_payload[key] = value.replace("${domain}", parameters["domain"])
        
        # 替换其他可能的参数占位符（如target, url等）
        for param_name, param_value in parameters.items():
            placeholder = f"${{{param_name}}}"
            for key, value in list(api_payload.items()):
                if isinstance(value, str) and placeholder in value:
                    api_payload[key] = value.replace(placeholder, param_value)
    
    print("参数替换后的步骤信息:")
    print(f"  api_call.payload: {next_step_info['api_call']['payload']}")
    print()
    
    # 验证结果
    expected_domain = "www.sdt.com"
    actual_domain = next_step_info['api_call']['payload']['domain']
    
    if actual_domain == expected_domain:
        print(f"[PASS] 域名参数已正确替换: {actual_domain}")
        return True
    else:
        print(f"[FAIL] 预期: {expected_domain}, 实际: {actual_domain}")
        return False


async def test_with_real_coordinator():
    """使用真实的coordinator测试"""
    print("\n" + "="*80)
    print("🧪 使用真实Coordinator测试参数替换")
    print("="*80 + "\n")
    
    try:
        from backend.agents.coordinator import get_agent_coordinator
        
        # 初始化协调器（coordinator会自动初始化）
        coordinator = get_agent_coordinator()
        
        # 创建会话
        session_id = "test_dns_fix_" + str(int(asyncio.get_event_loop().time()))
        
        # 模拟问题描述
        problem_description = "我无法打开www.sdt.com"
        
        print(f"📝 问题描述: {problem_description}")
        print(f"🆔 会话ID: {session_id}")
        print()
        
        # 调用诊断
        print("🔍 开始诊断...")
        result = await coordinator.diagnose(
            session_id=session_id,
            problem_description=problem_description,
            context={}
        )
        
        print("\n📊 诊断结果:")
        print(f"  类型: {result.get('type')}")
        print(f"  分析: {result.get('analysis', '')[:100]}...")
        
        # 检查next_step中的api_call
        next_step = result.get('next_step', {})
        api_call = next_step.get('api_call')
        
        if api_call:
            print(f"\n📡 API调用信息:")
            print(f"  方法: {api_call.get('method')}")
            print(f"  端点: {api_call.get('endpoint')}")
            print(f"  参数: {api_call.get('payload')}")
            
            # 验证域名参数
            payload = api_call.get('payload', {})
            domain = payload.get('domain')
            
            if domain and '${' not in domain:
                print(f"\n✅ 参数替换成功！域名: {domain}")
                return True
            else:
                print(f"\n❌ 参数替换失败！域名仍包含占位符: {domain}")
                return False
        else:
            print("\n⚠️ 未找到api_call信息")
            return False
            
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主测试函数"""
    print("\n" + "🚀 " * 20)
    print("DNS参数替换修复测试")
    print("🚀 " * 20)
    
    # 测试1: 单元测试参数替换逻辑
    test1_passed = await test_dns_parameter_replacement()
    
    # 测试2: 集成测试（使用真实coordinator）
    print("\n" + "-"*80 + "\n")
    test2_passed = await test_with_real_coordinator()
    
    # 总结
    print("\n" + "="*80)
    print("📋 测试总结")
    print("="*80)
    print(f"  单元测试: {'✅ 通过' if test1_passed else '❌ 失败'}")
    print(f"  集成测试: {'✅ 通过' if test2_passed else '❌ 失败'}")
    print("="*80 + "\n")
    
    return test1_passed and test2_passed


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
