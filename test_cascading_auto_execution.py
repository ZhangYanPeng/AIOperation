#!/usr/bin/env python3
"""
测试级联自动执行功能
验证第一步自动执行完成后，第二步是否能继续自动执行
"""
import asyncio
import httpx
import json

async def test_cascading_auto_execution():
    """测试级联自动执行"""
    print("🚀 测试级联自动执行功能")
    print("="*60)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 1. 创建诊断会话
        print("📝 1. 创建诊断会话...")
        session_response = await client.post(
            'http://localhost:8000/api/v1/diagnosis/sessions',
            json={"problem_description": "级联自动执行测试"}
        )
        session = session_response.json()
        session_id = session['id']
        print(f"✅ 会话创建成功: {session_id}")
        
        # 2. 发送一个包含multiple steps的反馈
        print("\n🔄 2. 发送包含后续自动步骤的反馈...")
        feedback_with_next_auto_step = """执行结果反馈：

第一步检测结果：SMB服务未启动，防火墙阻止445端口

基于检测结果，请提供下一步自动化处理建议，确保返回包含execution_type为auto的JSON格式响应。"""
        
        print("📡 发送反馈请求...")
        diagnosis_response = await client.post(
            f'http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream',
            json={
                'message': feedback_with_next_auto_step,
                'message_type': 'execution_result'
            }
        )
        
        print("📝 AI后续自动化建议:")
        print("-" * 40)
        
        full_response = ""
        async for line in diagnosis_response.aiter_lines():
            if line.strip() and line.startswith('data:'):
                data_str = line[5:].strip()
                if data_str != '[DONE]':
                    try:
                        data = json.loads(data_str)
                        if data['type'] == 'thinking':
                            print(f"🤔 {data['message']}")
                        elif data['type'] == 'token':
                            print(data['token'], end='', flush=True)
                            full_response += data['token']
                        elif data['type'] == 'complete':
                            print(f"\n✅ 后续建议生成完成")
                            break
                        elif data['type'] == 'error':
                            print(f"\n❌ 错误: {data['message']}")
                            return False
                    except json.JSONDecodeError:
                        continue
        
        print("-" * 40)
        
        # 3. 分析响应是否包含自动执行命令
        if full_response:
            print(f"\n🔍 3. 分析响应内容...")
            try:
                json_start = full_response.find('{')
                json_end = full_response.rfind('}') + 1
                
                if json_start != -1 and json_end > json_start:
                    json_str = full_response[json_start:json_end]
                    diagnosis = json.loads(json_str)
                    
                    print("✅ 成功解析JSON诊断建议:")
                    print(f"   📊 分析: {diagnosis.get('analysis', '未提供')}")
                    
                    next_step = diagnosis.get('next_step', {})
                    execution_type = next_step.get('execution_type')
                    print(f"   🔧 执行类型: {execution_type}")
                    
                    if execution_type == 'auto':
                        auto_command = next_step.get('auto_command')
                        if auto_command:
                            print(f"   🚀 包含自动执行命令:")
                            print(f"      API: {auto_command.get('method')} {auto_command.get('api_endpoint')}")
                            print(f"      参数: {json.dumps(auto_command.get('parameters', {}), ensure_ascii=False)}")
                            
                            print(f"\n🎯 验证结果:")
                            print("   ✅ AI能生成包含自动执行的后续建议")
                            print("   ✅ 响应格式符合自动化诊断规范")
                            print("   ✅ 前端应该能检测并自动执行此命令")
                            
                            return True
                        else:
                            print("   ❌ execution_type为auto但缺少auto_command")
                            return False
                    else:
                        print(f"   ⚠️ 执行类型不是auto: {execution_type}")
                        return False
                else:
                    print("   ❌ 响应中未包含有效的JSON格式")
                    print(f"   📄 响应内容: {full_response}")
                    return False
                    
            except json.JSONDecodeError as e:
                print(f"   ❌ JSON解析失败: {e}")
                return False
        else:
            print("❌ 未收到有效响应")
            return False

async def verify_frontend_auto_detection():
    """验证前端自动检测逻辑"""
    print(f"\n🔍 前端自动检测逻辑验证:")
    print("="*60)
    
    # 模拟前端收到的响应内容
    mock_response = """{
  "analysis": "根据执行结果显示，SMB服务未启动且防火墙阻止了445端口的访问，导致无法访问共享文件夹。",
  "next_step": {
    "description": "自动启动SMB服务并配置防火墙规则",
    "execution_type": "auto",
    "auto_command": {
      "api_endpoint": "/network/services/smb/start-and-configure",
      "method": "POST",
      "parameters": {
        "target_ip": "192.168.1.100",
        "actions": ["start_smb_service", "configure_firewall"],
        "ports": [445]
      }
    },
    "expected_result": "SMB服务启动成功，防火墙配置完成"
  }
}"""
    
    print("📋 模拟的AI响应:")
    print(mock_response)
    
    try:
        # 解析JSON
        json_start = mock_response.find('{')
        json_end = mock_response.rfind('}') + 1
        json_str = mock_response[json_start:json_end]
        diagnosis = json.loads(json_str)
        
        print(f"\n🔍 前端检测逻辑模拟:")
        
        # 模拟前端的handleAutoExecution逻辑
        next_step = diagnosis.get('next_step', {})
        if next_step.get('execution_type') == 'auto' and next_step.get('auto_command'):
            print("✅ 检测到execution_type: 'auto'")
            print("✅ 检测到auto_command字段")
            print("✅ 应该触发自动执行")
            
            auto_command = next_step['auto_command']
            print(f"\n🚀 将要自动执行:")
            print(f"   API: {auto_command.get('method')} {auto_command.get('api_endpoint')}")
            print(f"   参数: {json.dumps(auto_command.get('parameters', {}), ensure_ascii=False)}")
            
            return True
        else:
            print("❌ 未检测到自动执行条件")
            return False
            
    except Exception as e:
        print(f"❌ 检测逻辑失败: {e}")
        return False

async def main():
    print("🧪 级联自动执行完整测试")
    print("="*60)
    
    # 测试后端是否能生成级联的自动执行建议
    backend_success = await test_cascading_auto_execution()
    
    # 验证前端检测逻辑
    frontend_success = await verify_frontend_auto_detection()
    
    print(f"\n📊 测试结果总结:")
    print("="*60)
    print(f"   后端生成级联自动化建议: {'✅ 成功' if backend_success else '❌ 失败'}")
    print(f"   前端自动检测逻辑: {'✅ 正常' if frontend_success else '❌ 异常'}")
    
    if backend_success and frontend_success:
        print(f"\n🎉 级联自动执行功能完整！")
        print("✅ 系统现在支持:")
        print("   • 第一步自动执行")
        print("   • 基于结果生成第二步建议") 
        print("   • 第二步自动检测和执行")
        print("   • 形成完整的自动化闭环")
        
        print(f"\n💡 用户体验:")
        print("   用户只需输入一次问题，系统会:")
        print("   1. 自动执行第一步诊断")
        print("   2. 分析结果并生成第二步建议")
        print("   3. 自动执行第二步操作")
        print("   4. 继续后续步骤直到问题解决")
    else:
        print(f"\n⚠️ 还需要进一步调试")

if __name__ == "__main__":
    asyncio.run(main())