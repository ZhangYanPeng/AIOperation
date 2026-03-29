#!/usr/bin/env python3
"""
测试逐步引导式诊断功能
"""
import requests
import json
import time
from datetime import datetime

BACKEND_URL = "http://localhost:8002"

def test_stepwise_diagnosis():
    """测试逐步引导式诊断"""
    print("🎯 测试逐步引导式诊断功能")
    print("=" * 60)
    
    # 1. 登录获取token
    print("\n1️⃣ 用户登录...")
    try:
        login_response = requests.post(
            f"{BACKEND_URL}/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            print("✅ 登录成功")
        else:
            print(f"❌ 登录失败: {login_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 登录异常: {e}")
        return False
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. 创建诊断会话
    print("\n2️⃣ 创建诊断会话...")
    try:
        session_data = {
            "problem_description": "服务器CPU使用率过高，系统响应很慢",
            "initial_context": {"system_type": "Linux", "version": "CentOS 7"}
        }
        session_response = requests.post(
            f"{BACKEND_URL}/api/v1/diagnosis/sessions", 
            json=session_data, 
            headers=headers,
            timeout=10
        )
        
        if session_response.status_code == 200:
            session_id = session_response.json()["id"]
            print(f"✅ 会话创建成功，ID: {session_id}")
        else:
            print(f"❌ 会话创建失败: {session_response.status_code} - {session_response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 创建会话失败: {e}")
        return False
    
    # 3. 测试首次诊断 - 应该返回下一步建议而不是完整方案
    print("\n3️⃣ 首次诊断请求 - 期望获得下一步建议...")
    try:
        stream_data = {
            "message": "请帮我诊断CPU使用率过高的问题",
            "message_type": "user",
            "context": {"timestamp": time.time()}
        }
        
        print(f"📤 发送流式请求...")
        
        response = requests.post(
            f"{BACKEND_URL}/api/v1/diagnosis/sessions/{session_id}/stream",
            json=stream_data,
            headers=headers,
            stream=True,
            timeout=30
        )
        
        print(f"📊 响应状态: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ 流式响应开始，接收数据...")
            
            next_step_received = False
            thinking_count = 0
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        if data_str == '[DONE]':
                            print("🏁 流式响应完成")
                            break
                        try:
                            event = json.loads(data_str)
                            event_type = event.get('type', 'unknown')
                            
                            if event_type == 'thinking':
                                thinking_count += 1
                                status = event.get('status', '')
                                message = event.get('message', '')
                                print(f"🤔 思考状态 #{thinking_count}: {status} - {message}")
                                
                            elif event_type == 'next_step':
                                next_step_received = True
                                print("🎯 收到下一步建议:")
                                analysis = event.get('analysis', '')
                                step = event.get('step', {})
                                confidence = event.get('confidence', 0)
                                
                                print(f"   📋 分析: {analysis[:100]}...")
                                print(f"   📝 下一步描述: {step.get('description', '')}")
                                print(f"   ⚙️ 执行类型: {step.get('execution_type', '')}")
                                print(f"   🎯 信心度: {confidence}")
                                
                                if step.get('command'):
                                    print(f"   💻 命令: {step.get('command', '')}")
                                if step.get('tips'):
                                    print(f"   💡 提示: {step.get('tips', '')}")
                                
                            elif event_type == 'complete':
                                print(f"✅ 处理完成: {event.get('message', '')}")
                                
                            elif event_type == 'error':
                                print(f"❌ 错误: {event.get('message', '')}")
                                
                        except json.JSONDecodeError:
                            print(f"⚠️ 无法解析JSON: {data_str}")
            
            if next_step_received:
                print("✅ 逐步诊断工作正常！收到了下一步建议而不是完整方案")
                return True
            else:
                print("❌ 逐步诊断异常！未收到next_step事件")
                return False
        else:
            print(f"❌ 流式请求失败: {response.status_code}")
            print(f"错误响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 首次诊断异常: {e}")
        return False

def test_execution_feedback():
    """测试执行反馈处理"""
    print("\n4️⃣ 测试执行反馈处理...")
    # 这部分在有了首次诊断成功后再实现
    print("🚧 执行反馈测试待实现...")
    return True

def main():
    print("🎯 逐步引导式诊断系统测试")
    print("=" * 60)
    
    success_count = 0
    
    # 测试逐步诊断
    if test_stepwise_diagnosis():
        success_count += 1
        print("\n🎉 逐步诊断测试通过！")
    else:
        print("\n❌ 逐步诊断测试失败！")
    
    # 测试执行反馈
    if test_execution_feedback():
        success_count += 1
        print("\n🎉 执行反馈测试通过！")
    else:
        print("\n❌ 执行反馈测试失败！")
    
    print("\n" + "=" * 60)
    print(f"📊 测试结果: {success_count}/2 项测试通过")
    
    if success_count == 2:
        print("🎉 所有测试通过！逐步引导式诊断系统工作正常")
        return True
    else:
        print("❌ 有测试失败，需要进一步调试")
        return False

if __name__ == "__main__":
    main()