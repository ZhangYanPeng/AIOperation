#!/usr/bin/env python3
"""
测试自动反馈功能
"""
import asyncio
import httpx
import json

async def test_auto_feedback():
    """测试自动反馈是否能正常生成后续建议"""
    print("🧪 测试自动反馈功能")
    print("="*60)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 1. 创建诊断会话
        print("📝 1. 创建诊断会话...")
        session_response = await client.post(
            'http://localhost:8000/api/v1/diagnosis/sessions',
            json={"problem_description": "测试自动反馈"}
        )
        session = session_response.json()
        session_id = session['id']
        print(f"✅ 会话创建成功: {session_id}")
        
        # 2. 发送执行结果反馈
        print("\n🔄 2. 发送模拟的执行结果反馈...")
        feedback_content = """执行结果反馈：

原始诊断：共享文件夹无法访问通常由SMB服务未启动、网络连通性问题或防火墙阻止导致

执行结果：
{
  "status": "success",
  "target_ip": "192.168.1.100",
  "test_results": {
    "connectivity": {
      "reachable": true,
      "latency": "8ms",
      "status": "ok"
    },
    "smb_service": {
      "running": false,
      "port_445_open": false,
      "service_name": "Server",
      "status": "stopped"
    },
    "firewall": {
      "smb_allowed": false,
      "port_445_blocked": true,
      "status": "blocking"
    }
  },
  "diagnosis": "SMB服务未启动且防火墙阻止445端口访问",
  "recommendations": ["启动SMB服务", "配置防火墙允许端口445"],
  "auto_fix_available": true
}

请基于上述执行结果给出下一步的处理建议。"""
        
        diagnosis_response = await client.post(
            f'http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream',
            json={
                'message': feedback_content,
                'message_type': 'execution_result',
                'context': {
                    'timestamp': '2025-10-10T07:35:00Z',
                    'is_execution_result': True
                }
            }
        )
        
        print("📝 AI后续建议:")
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
        
        if full_response:
            print(f"\n🎯 成功生成后续建议！")
            print(f"📄 内容长度: {len(full_response)} 字符")
            
            # 检查是否包含自动化建议
            if 'auto' in full_response.lower() or 'execution_type' in full_response:
                print("✅ 包含自动化执行建议")
            else:
                print("⚠️ 未包含自动化执行建议")
                
            return True
        else:
            print("❌ 未生成有效的后续建议")
            return False

if __name__ == "__main__":
    success = asyncio.run(test_auto_feedback())
    
    if success:
        print(f"\n🎉 自动反馈功能测试成功！")
        print("✅ 系统能够基于执行结果生成后续诊断建议")
    else:
        print(f"\n❌ 自动反馈功能测试失败")
        print("⚠️ 需要进一步调试后端服务")