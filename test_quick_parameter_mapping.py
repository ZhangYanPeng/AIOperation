"""
快速验证知识库文档读取和参数映射功能
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

import asyncio
import json
from agents.coordinator import get_agent_coordinator


async def quick_test():
    """快速测试"""
    print("=" * 80)
    print("快速验证: 知识库驱动的参数映射")
    print("=" * 80)
    print()
    
    coordinator = get_agent_coordinator()
    
    # 步骤1: 验证知识库文档能否读取
    print("步骤1: 验证知识库文档读取...")
    try:
        mapping_doc = await coordinator._read_knowledge_document("parameter_mapping_network.md")
        if mapping_doc:
            print(f"✅ 成功读取知识库文档 (长度: {len(mapping_doc)} 字符)")
            print(f"   文档预览: {mapping_doc[:200]}...")
        else:
            print("❌ 知识库文档读取失败")
            return False
    except Exception as e:
        print(f"❌ 读取知识库文档时出错: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print()
    
    # 步骤2: 测试简单的参数映射
    print("步骤2: 测试基本参数映射...")
    
    api_call = {
        "method": "POST",
        "endpoint": "/api/v1/dns/resolve",
        "payload": {
            "domain": "${domain}"
        }
    }
    
    parameters = {
        "domain": "www.test.com"
    }
    
    context = {
        "step_count": 0,
        "classification": {
            "diagnosis_type": "website_access",
            "parameters": parameters
        }
    }
    
    print(f"  原始API调用: {json.dumps(api_call, ensure_ascii=False)}")
    print(f"  参数: {json.dumps(parameters, ensure_ascii=False)}")
    print()
    
    try:
        result = await coordinator._apply_parameter_mapping_from_knowledge(
            api_call=api_call,
            context=context,
            parameters=parameters,
            previous_results=[]
        )
        
        print(f"  映射后: {json.dumps(result, ensure_ascii=False)}")
        print()
        
        # 验证
        actual_domain = result.get("payload", {}).get("domain")
        if actual_domain == "www.test.com":
            print("✅ 参数映射成功!")
            return True
        else:
            print(f"❌ 参数映射失败: 期望 'www.test.com', 实际 '{actual_domain}'")
            return False
            
    except Exception as e:
        print(f"❌ 参数映射时出错: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    print()
    print("🚀 知识库驱动参数映射 - 快速验证")
    print()
    
    success = await quick_test()
    
    print()
    print("=" * 80)
    if success:
        print("🎉 验证通过! 知识库驱动的参数映射功能正常工作!")
    else:
        print("⚠️ 验证失败! 请检查:")
        print("  1. Ollama服务是否正常运行")
        print("  2. 知识库文档是否存在")
        print("  3. 后端服务是否正确启动")
    print("=" * 80)
    print()


if __name__ == "__main__":
    asyncio.run(main())
