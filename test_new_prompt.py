#!/usr/bin/env python3
"""简单测试自动化诊断"""
import asyncio
import httpx
import json

async def test_new_prompt():
    print("🧪 测试新的自动化诊断提示词...")
    
    # 创建会话
    session_data = {"problem_description": "共享文件夹访问测试"}
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 创建会话
        response = await client.post(
            'http://localhost:8000/api/v1/diagnosis/sessions',
            json=session_data
        )
        session = response.json()
        print(f"✅ 会话创建成功: {session['id']}")
        
        # 获取诊断建议
        print("🤖 开始AI诊断...")
        diagnosis_response = await client.post(
            f"http://localhost:8000/api/v1/diagnosis/sessions/{session['id']}/stream",
            json={'message': '我的电脑无法访问192.168.1.100的共享文件夹，请提供可自动执行的诊断步骤'}
        )
        
        # 收集完整响应
        full_response = ""
        print("📝 AI响应:")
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
                            print(f"\n\n✅ 诊断完成")
                            break
                        elif data['type'] == 'error':
                            print(f"\n❌ 错误: {data['message']}")
                            return
                    except json.JSONDecodeError:
                        continue
        
        print("-" * 50)
        print(f"\n📋 完整AI响应内容:")
        print(full_response)
        
        # 尝试解析JSON结构
        try:
            json_start = full_response.find('{')
            json_end = full_response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = full_response[json_start:json_end]
                diagnosis = json.loads(json_str)
                
                print(f"\n🎯 成功解析结构化诊断:")
                print(f"   📊 分析: {diagnosis.get('analysis', '未提供')}")
                
                next_step = diagnosis.get('next_step', {})
                print(f"   🔧 下一步: {next_step.get('description', '未提供')}")
                print(f"   ⚙️ 执行类型: {next_step.get('execution_type', '未知')}")
                
                if next_step.get('execution_type') == 'auto':
                    auto_cmd = next_step.get('auto_command', {})
                    print(f"   🚀 自动命令: {auto_cmd.get('method', 'GET')} {auto_cmd.get('api_endpoint', '未指定')}")
                    print(f"   📋 参数: {auto_cmd.get('parameters', {})}")
                else:
                    print(f"   👥 需要人工执行的步骤:")
                    for step in next_step.get('manual_steps', []):
                        print(f"      • {step}")
                        
            else:
                print("\n⚠️ 响应不包含有效的JSON结构")
                
        except json.JSONDecodeError as e:
            print(f"\n⚠️ JSON解析失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_new_prompt())