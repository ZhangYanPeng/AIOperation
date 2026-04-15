#!/usr/bin/env python3
"""
测试修复后的诊断系统 - 验证是否符合自动化执行规范
"""
import asyncio
import httpx
import json

async def test_fixed_diagnosis_format():
    """测试修复后的诊断格式是否符合规范"""
    print("🧪 测试修复后的诊断系统...")
    print("="*60)
    
    # 创建会话
    session_data = {"problem_description": "我的电脑无法访问共享文件夹"}
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 创建会话
        print("📝 创建诊断会话...")
        response = await client.post(
            'http://localhost:8000/api/v1/diagnosis/sessions',
            json=session_data
        )
        session = response.json()
        print(f"✅ 会话创建成功: {session['id']}")
        
        # 获取诊断建议
        print("\n🤖 开始AI诊断分析...")
        diagnosis_response = await client.post(
            f"http://localhost:8000/api/v1/diagnosis/sessions/{session['id']}/stream",
            json={'message': '我的电脑无法访问192.168.1.100的共享文件夹，请提供自动化诊断'}
        )
        
        # 收集完整响应
        full_response = ""
        print("📝 AI响应内容:")
        print("-" * 50)
        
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
                            print(f"\n\n✅ AI分析完成")
                            break
                        elif data['type'] == 'error':
                            print(f"\n❌ 错误: {data['message']}")
                            return
                    except json.JSONDecodeError:
                        continue
        
        print("-" * 50)
        
        # 验证响应格式
        await validate_diagnosis_format(full_response)

async def validate_diagnosis_format(ai_response):
    """验证诊断响应是否符合规范"""
    print(f"\n🔍 验证诊断响应格式...")
    
    try:
        # 提取JSON部分
        json_start = ai_response.find('{')
        json_end = ai_response.rfind('}') + 1
        
        if json_start == -1 or json_end <= json_start:
            print("❌ 未找到有效的JSON响应")
            return False
            
        json_str = ai_response[json_start:json_end]
        diagnosis = json.loads(json_str)
        
        print("✅ JSON格式有效")
        
        # 验证必需字段
        required_fields = ['analysis', 'next_step']
        for field in required_fields:
            if field not in diagnosis:
                print(f"❌ 缺少必需字段: {field}")
                return False
            print(f"✅ 包含字段: {field}")
        
        next_step = diagnosis['next_step']
        
        # 验证next_step的必需字段
        next_step_fields = ['description', 'execution_type', 'expected_result']
        for field in next_step_fields:
            if field not in next_step:
                print(f"❌ next_step缺少必需字段: {field}")
                return False
            print(f"✅ next_step包含字段: {field}")
        
        # 验证execution_type
        execution_type = next_step.get('execution_type')
        print(f"📋 执行类型: {execution_type}")
        
        if execution_type == 'auto':
            # 验证自动执行的必需字段
            if 'auto_command' not in next_step:
                print("❌ execution_type为auto但缺少auto_command字段")
                return False
            
            auto_command = next_step['auto_command']
            
            # 验证auto_command的必需字段
            auto_command_fields = ['api_endpoint', 'method', 'parameters']
            for field in auto_command_fields:
                if field not in auto_command:
                    print(f"❌ auto_command缺少必需字段: {field}")
                    return False
                print(f"✅ auto_command包含字段: {field}")
            
            # 验证parameters不能包含占位符
            parameters = auto_command.get('parameters', {})
            for key, value in parameters.items():
                if isinstance(value, str) and ('{' in value or '}' in value):
                    print(f"❌ parameters包含占位符: {key}={value}")
                    return False
            
            print("✅ parameters不包含占位符")
            
            # 验证不能同时有manual_steps
            if 'manual_steps' in next_step:
                print("❌ execution_type为auto但同时包含manual_steps")
                return False
            
            print("✅ 没有同时包含manual_steps")
            
        elif execution_type == 'manual':
            # 验证人工执行的必需字段
            if 'manual_steps' not in next_step:
                print("❌ execution_type为manual但缺少manual_steps字段")
                return False
            print("✅ 包含manual_steps字段")
            
            # 验证不能同时有auto_command
            if 'auto_command' in next_step:
                print("❌ execution_type为manual但同时包含auto_command")
                return False
            
            print("✅ 没有同时包含auto_command")
        
        # 验证expected_result是字符串
        expected_result = next_step.get('expected_result')
        if not isinstance(expected_result, str):
            print(f"❌ expected_result必须是字符串，当前类型: {type(expected_result)}")
            return False
        
        print("✅ expected_result是字符串类型")
        
        # 显示完整的诊断建议
        print(f"\n📊 完整的诊断建议:")
        print("="*50)
        print(json.dumps(diagnosis, ensure_ascii=False, indent=2))
        print("="*50)
        
        # 模拟自动执行（如果是auto类型）
        if execution_type == 'auto':
            await simulate_auto_execution(next_step['auto_command'])
        
        return True
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON解析失败: {e}")
        print(f"📋 原始响应: {ai_response}")
        return False

async def simulate_auto_execution(auto_command):
    """模拟自动执行"""
    print(f"\n🚀 模拟自动执行:")
    print("-" * 30)
    
    endpoint = auto_command.get('api_endpoint')
    method = auto_command.get('method') 
    parameters = auto_command.get('parameters', {})
    
    print(f"📡 API调用: {method} {endpoint}")
    print(f"📋 参数: {json.dumps(parameters, ensure_ascii=False, indent=2)}")
    
    # 模拟执行结果
    if 'smb' in endpoint.lower():
        result = {
            "status": "success",
            "target_ip": parameters.get('target_ip', '192.168.1.100'),
            "connectivity_check": True,
            "smb_service_status": {
                "running": False,
                "port_445_open": False,
                "error": "SMB服务未启动"
            },
            "recommendations": [
                "启动SMB服务",
                "配置防火墙允许端口445"
            ]
        }
    else:
        result = {
            "status": "success", 
            "message": "API调用成功",
            "data": parameters
        }
    
    print(f"✅ 执行结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    asyncio.run(test_fixed_diagnosis_format())