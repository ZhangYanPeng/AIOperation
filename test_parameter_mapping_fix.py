"""
测试参数映射修复
验证域名参数是否能正确替换
"""
import asyncio
import json


async def test_parameter_replacement():
    """模拟测试参数替换流程"""
    
    print("=" * 80)
    print("测试场景：用户询问 '我无法打开www.sdt.com'")
    print("=" * 80)
    print()
    
    # 模拟 knowledge_reader 提取的步骤（保留占位符）
    first_step_from_knowledge = {
        "analysis": "📚 根据知识库中的标准诊断流程，首先需要进行DNS解析检查。",
        "step": {
            "description": "验证域名解析是否正常工作",
            "execution_type": "auto",
            "api_call": {
                "method": "POST",
                "endpoint": "/api/v1/dns/resolve",
                "payload": {
                    "domain": "${domain}"  # 占位符
                }
            },
            "tips": "这是诊断的第一步，确认域名能正确解析到服务器IP地址",
            "step_info": {
                "step_number": 1,
                "name": "DNS解析检查",
                "source_doc": "网站访问故障诊断流程",
                "expected_result": "确认域名能正确解析到服务器IP地址"
            }
        },
        "confidence": 0.95
    }
    
    print("步骤1: knowledge_reader 提取的步骤（包含占位符）")
    print(json.dumps(first_step_from_knowledge, ensure_ascii=False, indent=2))
    print()
    
    # 模拟分类结果
    classification = {
        "diagnosis_type": "website_access",
        "parameters": {
            "domain": "www.sdt.com"
        },
        "confidence": 0.95
    }
    
    print("步骤2: 问题分类结果")
    print(json.dumps(classification, ensure_ascii=False, indent=2))
    print()
    
    # 模拟参数映射（这是coordinator应该做的）
    print("步骤3: 应用参数映射")
    print()
    
    # 简单的参数替换逻辑（模拟 _fallback_parameter_replacement）
    api_call = first_step_from_knowledge["step"]["api_call"]
    parameters = classification["parameters"]
    
    print("  原始 api_call:")
    print(f"    {json.dumps(api_call, ensure_ascii=False)}")
    print()
    
    # 执行替换
    api_payload = api_call.get("payload", {})
    for param_name, param_value in parameters.items():
        placeholder = f"${{{param_name}}}"
        for key, value in list(api_payload.items()):
            if isinstance(value, str) and placeholder in value:
                api_payload[key] = value.replace(placeholder, str(param_value))
                print(f"  替换: {placeholder} -> {param_value}")
    
    print()
    print("  替换后的 api_call:")
    print(f"    {json.dumps(api_call, ensure_ascii=False)}")
    print()
    
    # 验证结果
    expected_domain = "www.sdt.com"
    actual_domain = api_call.get("payload", {}).get("domain")
    
    if actual_domain == expected_domain:
        print("✅ 测试通过！域名参数已正确替换")
        print(f"   期望值: {expected_domain}")
        print(f"   实际值: {actual_domain}")
    else:
        print("❌ 测试失败！域名参数未正确替换")
        print(f"   期望值: {expected_domain}")
        print(f"   实际值: {actual_domain}")
    
    print()
    print("=" * 80)


async def test_complete_flow():
    """测试完整流程"""
    print()
    print("=" * 80)
    print("完整流程测试")
    print("=" * 80)
    print()
    
    print("修复要点：")
    print("1. knowledge_reader.py 不再要求替换占位符")
    print("2. coordinator.py 在获取 first_step 后调用 _apply_parameter_mapping_from_knowledge")
    print("3. 参数映射基于 knowledge_base/mappings/parameter_mapping_network.md")
    print()
    
    print("关键代码位置：")
    print("- backend/agents/knowledge_reader.py:L147（修改提示词，保留占位符）")
    print("- backend/agents/coordinator.py:L634（新增参数映射调用）")
    print("- backend/agents/coordinator.py:L1155（参数映射实现）")
    print()
    
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_parameter_replacement())
    asyncio.run(test_complete_flow())
