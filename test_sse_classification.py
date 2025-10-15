"""
测试SSE分类事件是否正确发送
"""
import asyncio
import aiohttp
import json

async def test_sse_classification():
    """测试SSE分类事件"""
    # 先创建会话
    async with aiohttp.ClientSession() as session:
        # 创建诊断会话
        create_url = "http://localhost:8000/api/v1/diagnosis/sessions"
        create_data = {
            "problem_description": "网站www.example.com无法访问",
            "initial_context": {}
        }
        
        print("📝 创建诊断会话...")
        async with session.post(create_url, json=create_data) as resp:
            session_data = await resp.json()
            session_id = session_data.get("id")
            print(f"✅ 会话创建成功: {session_id}")
        
        # 发送流式请求
        stream_url = f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream"
        stream_data = {
            "message": "网站www.example.com无法访问，请帮我诊断",
            "message_type": "user",
            "context": {}
        }
        
        print(f"\n🌊 发送流式请求到: {stream_url}")
        print(f"📦 请求数据: {stream_data}")
        
        classification_received = False
        event_count = 0
        
        async with session.post(stream_url, json=stream_data) as resp:
            print(f"📨 响应状态: {resp.status}")
            print(f"📋 响应头: {dict(resp.headers)}")
            
            if resp.status != 200:
                error_text = await resp.text()
                print(f"❌ 请求失败: {error_text}")
                return
            
            print("\n🔄 开始读取SSE流...")
            
            current_event = None
            async for line in resp.content:
                line_text = line.decode('utf-8').strip()
                
                if not line_text or line_text.startswith(':'):
                    continue
                
                if line_text.startswith('event: '):
                    current_event = line_text[7:].strip()
                    print(f"\n📌 事件类型: {current_event}")
                
                elif line_text.startswith('data: '):
                    data_text = line_text[6:]
                    
                    if data_text == '[DONE]':
                        print("\n🏁 流式响应完成")
                        break
                    
                    try:
                        data = json.loads(data_text)
                        event_type = data.get('type', current_event)
                        event_count += 1
                        
                        print(f"📦 事件 #{event_count}: {event_type}")
                        
                        if event_type == 'classification':
                            classification_received = True
                            print(f"  🎯 诊断类型: {data.get('diagnosis_type')}")
                            print(f"  📊 置信度: {data.get('confidence')}")
                            print(f"  📝 原因: {data.get('reasoning')}")
                            print(f"  🔧 参数: {data.get('parameters')}")
                        
                        elif event_type == 'agent_call':
                            print(f"  🤖 智能体: {data.get('agent_name')} - {data.get('action')}")
                        
                        elif event_type == 'step_update':
                            print(f"  ✅ 步骤: {data.get('step')} - {data.get('message')}")
                        
                        elif event_type == 'thinking':
                            print(f"  💭 思考: {data.get('message')} (进度: {data.get('progress')}%)")
                        
                        elif event_type == 'error':
                            print(f"  ❌ 错误: {data.get('message')}")
                        
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析失败: {data_text[:100]}")
        
        print(f"\n\n📊 测试结果:")
        print(f"  总事件数: {event_count}")
        print(f"  分类事件接收: {'✅ 成功' if classification_received else '❌ 失败'}")
        
        if not classification_received:
            print("\n⚠️ 警告：没有收到分类事件！")
            print("   可能的原因：")
            print("   1. 后端没有正确yield分类事件")
            print("   2. 分类智能体处理失败")
            print("   3. SSE格式化问题")

if __name__ == "__main__":
    print("🧪 开始测试SSE分类事件...\n")
    asyncio.run(test_sse_classification())
