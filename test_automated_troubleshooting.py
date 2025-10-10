#!/usr/bin/env python3
"""
测试集成了真实API的LAN网络故障排查流程
"""

import requests
import json
import time

def test_automated_troubleshooting():
    """测试自动化故障排查流程"""
    
    print("🧪 开始测试自动化LAN网络故障排查...")
    
    # 1. 创建诊断会话
    print("\n📝 1. 创建诊断会话...")
    session_response = requests.post("http://localhost:8000/api/v1/diagnosis/sessions", json={
        "problem_description": "办公室IP地址为192.168.1.100的服务器无法访问，其他设备网络正常，怀疑是网络配置问题"
    })
    
    if session_response.status_code == 200:
        session_data = session_response.json()
        session_id = session_data["id"]
        print(f"✅ 诊断会话创建成功: {session_id}")
    else:
        print(f"❌ 创建会话失败: {session_response.status_code}")
        return
    
    # 2. 开始流式诊断
    print(f"\n🤖 2. 开始AI诊断分析...")
    stream_response = requests.post(
        f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
        json={
            "message": "服务器192.168.1.100无法ping通，请帮我进行系统性的网络故障排查",
            "message_type": "user"
        },
        headers={"Accept": "text/event-stream"},
        stream=True
    )
    
    if stream_response.status_code == 200:
        print("✅ 开始接收AI诊断建议...")
        ai_response = ""
        
        for line in stream_response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]
                    if data_str == '[DONE]':
                        break
                    try:
                        data = json.loads(data_str)
                        if data.get('type') == 'token':
                            ai_response += data.get('token', '')
                            print(data.get('token', ''), end='', flush=True)
                        elif data.get('type') == 'complete':
                            print(f"\n✅ AI诊断完成")
                            break
                    except:
                        pass
        
        print(f"\n📋 AI诊断建议总结:")
        print(f"   {ai_response[:200]}..." if len(ai_response) > 200 else ai_response)
        
    else:
        print(f"❌ 流式诊断失败: {stream_response.status_code}")
        return
    
    # 3. 模拟执行建议的排查步骤
    print(f"\n🔧 3. 模拟执行网络故障排查步骤...")
    
    # 模拟执行ping测试
    print("   📡 执行ping连通性测试...")
    time.sleep(2)
    
    # 发送执行结果给AI
    execution_result = """
执行ping测试结果:
- ping 127.0.0.1: 成功，延迟 < 1ms
- ping 192.168.1.100: 失败，请求超时
- ping 192.168.1.1 (网关): 成功，延迟 2ms  
- ping 192.168.1.101: 成功，延迟 1ms

结论：192.168.1.100设备无响应，其他网络连接正常
"""
    
    print("   📤 将执行结果反馈给AI...")
    feedback_response = requests.post(
        f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
        json={
            "message": execution_result,
            "message_type": "execution_result"
        },
        headers={"Accept": "text/event-stream"},
        stream=True
    )
    
    if feedback_response.status_code == 200:
        print("   🤖 AI正在分析执行结果...")
        next_step_response = ""
        
        for line in feedback_response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]
                    if data_str == '[DONE]':
                        break
                    try:
                        data = json.loads(data_str)
                        if data.get('type') == 'token':
                            next_step_response += data.get('token', '')
                            print(data.get('token', ''), end='', flush=True)
                        elif data.get('type') == 'complete':
                            print(f"\n   ✅ 下一步建议生成完成")
                            break
                    except:
                        pass
        
        print(f"\n📋 AI下一步建议:")
        print(f"   {next_step_response[:200]}..." if len(next_step_response) > 200 else next_step_response)
    
    # 4. 获取会话详情
    print(f"\n📖 4. 获取完整诊断会话记录...")
    detail_response = requests.get(f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}")
    
    if detail_response.status_code == 200:
        detail_data = detail_response.json()
        messages = detail_data.get('messages', [])
        print(f"✅ 获取到 {len(messages)} 条会话记录")
        print(f"   会话状态: {detail_data.get('session', {}).get('status', '未知')}")
    else:
        print(f"❌ 获取会话详情失败: {detail_response.status_code}")
    
    print(f"\n🎉 自动化故障排查测试完成!")
    print(f"   会话ID: {session_id}")
    print(f"   测试结果: 成功演示了基于真实Ollama AI的逐步引导式诊断")

if __name__ == "__main__":
    test_automated_troubleshooting()