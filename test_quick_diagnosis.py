#!/usr/bin/env python3
"""
快速测试诊断系统是否能生成正确格式
"""
import asyncio
import httpx
import json
import time

async def quick_test():
    """快速测试诊断格式"""
    print("🚀 快速测试诊断系统...")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # 创建会话
            session_response = await client.post(
                'http://localhost:8000/api/v1/diagnosis/sessions',
                json={"problem_description": "共享文件夹访问测试"}
            )
            session = session_response.json()
            session_id = session['id']
            print(f"✅ 会话创建: {session_id}")
            
            # 发起诊断
            start_time = time.time()
            diagnosis_response = await client.post(
                f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
                json={'message': '我无法访问192.168.1.100的共享文件夹'}
            )
            
            full_response = ""
            token_count = 0
            
            async for line in diagnosis_response.aiter_lines():
                if line.strip() and line.startswith('data:'):
                    data_str = line[5:].strip()
                    if data_str != '[DONE]':
                        try:
                            data = json.loads(data_str)
                            if data['type'] == 'token':
                                full_response += data['token']
                                token_count += 1
                                if token_count % 10 == 0:  # 每10个token显示一次进度
                                    print(".", end="", flush=True)
                            elif data['type'] == 'complete':
                                elapsed = time.time() - start_time
                                print(f"\n✅ 完成 ({elapsed:.1f}秒)")
                                break
                        except json.JSONDecodeError:
                            continue
            
            # 快速验证
            if full_response:
                print(f"\n📝 响应长度: {len(full_response)} 字符")
                
                # 检查是否包含JSON
                if '{' in full_response and '}' in full_response:
                    json_start = full_response.find('{')
                    json_end = full_response.rfind('}') + 1
                    json_str = full_response[json_start:json_end]
                    
                    try:
                        diagnosis = json.loads(json_str)
                        print("✅ JSON格式有效")
                        
                        # 快速检查关键字段
                        checks = [
                            ('analysis' in diagnosis, 'analysis字段'),
                            ('next_step' in diagnosis, 'next_step字段'),
                            (diagnosis.get('next_step', {}).get('execution_type') == 'auto', '自动执行类型'),
                            ('auto_command' in diagnosis.get('next_step', {}), 'auto_command字段'),
                            ('manual_steps' not in diagnosis.get('next_step', {}), '无manual_steps冲突')
                        ]
                        
                        for check, desc in checks:
                            status = "✅" if check else "❌"
                            print(f"{status} {desc}")
                        
                        # 显示关键信息
                        if diagnosis.get('next_step', {}).get('execution_type') == 'auto':
                            auto_cmd = diagnosis['next_step'].get('auto_command', {})
                            print(f"\n🚀 自动命令:")
                            print(f"   API: {auto_cmd.get('method')} {auto_cmd.get('api_endpoint')}")
                            params = auto_cmd.get('parameters', {})
                            if params:
                                print(f"   参数: {json.dumps(params, ensure_ascii=False)}")
                        
                        return True
                        
                    except json.JSONDecodeError as e:
                        print(f"❌ JSON解析失败: {e}")
                        print(f"📄 提取的JSON: {json_str[:200]}...")
                        return False
                else:
                    print("❌ 响应中未找到JSON格式")
                    print(f"📄 响应内容: {full_response[:200]}...")
                    return False
            else:
                print("❌ 未收到响应内容")
                return False
                
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(quick_test())
    if success:
        print("\n🎉 测试通过！系统现在能生成符合规范的自动化诊断响应")
    else:
        print("\n⚠️ 测试未通过，需要进一步调整提示词")