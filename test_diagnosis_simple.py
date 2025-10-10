#!/usr/bin/env python3
"""简单的诊断测试脚本"""
import asyncio
import httpx
import json

async def test_diagnosis():
    print("🧪 开始测试AI诊断...")
    
    # 创建会话
    session_data = {
        'problem_description': 'LAN网络连接不稳定，部分客户端无法访问内网服务器，网络延迟很高'
    }
    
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
        print("🤖 开始AI诊断分析...")
        diagnosis_response = await client.post(
            f"http://localhost:8000/api/v1/diagnosis/sessions/{session['id']}/stream",
            json={'message': '请开始诊断网络问题'}
        )
        
        # 读取流式响应
        print("✅ 开始接收AI诊断建议...")
        ai_response = ""
        async for line in diagnosis_response.aiter_lines():
            if line.strip() and line.startswith('data:'):
                data_str = line[5:].strip()  # 移除 'data:' 前缀
                if data_str != '[DONE]':
                    try:
                        data = json.loads(data_str)
                        if data['type'] == 'thinking':
                            print(f"🤔 {data['message']}")
                        elif data['type'] == 'token':
                            print(data['token'], end='', flush=True)
                            ai_response += data['token']
                        elif data['type'] == 'complete':
                            print(f"\n\n✅ 诊断完成，使用模型: {data['model']}")
                            print(f"📊 生成的token数: {data.get('total_tokens', 0)}")
                        elif data['type'] == 'error':
                            print(f"\n❌ 错误: {data['message']}")
                            print(f"📋 详情: {data.get('details', '')}")
                            return
                    except json.JSONDecodeError:
                        continue
        
        print(f"\n\n📋 完整的AI诊断建议:")
        print("="*50)
        print(ai_response)
        print("="*50)

if __name__ == "__main__":
    asyncio.run(test_diagnosis())