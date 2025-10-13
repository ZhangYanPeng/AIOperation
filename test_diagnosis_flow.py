#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修改后的诊断流程
"""
import requests
import json
import time

def test_diagnosis_flow():
    """测试诊断流程"""
    
    base_url = "http://localhost:8000"
    
    # 1. 创建诊断会话
    print("1. 创建诊断会话...")
    session_data = {
        "problem_description": "无法访问www.baidu.com",
        "initial_context": {
            "user_id": "test_user",
            "timestamp": time.time()
        }
    }
    
    try:
        response = requests.post(f"{base_url}/api/v1/diagnosis/sessions", json=session_data)
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            session_id = result.get('id')  # 直接从结果获取id
            print(f"✅ 会话创建成功，ID: {session_id}")
            
            # 2. 发送流式诊断请求
            print("\n2. 开始流式诊断...")
            diagnosis_data = {
                "message": "无法访问www.baidu.com",
                "message_type": "user_message"
            }
            
            stream_response = requests.post(
                f"{base_url}/api/v1/diagnosis/sessions/{session_id}/stream",
                json=diagnosis_data,
                stream=True
            )
            
            print(f"流式响应状态码: {stream_response.status_code}")
            
            if stream_response.status_code == 200:
                print("📡 接收流式响应:")
                
                for line in stream_response.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        if decoded_line.startswith('data: '):
                            data = decoded_line[6:]  # 去掉 'data: ' 前缀
                            if data.strip() and data != '[DONE]':
                                try:
                                    event_data = json.loads(data)
                                    event_type = event_data.get('type')
                                    
                                    if event_type == 'thinking':
                                        status = event_data.get('status')
                                        message = event_data.get('message')
                                        progress = event_data.get('progress', 0)
                                        print(f"   💭 思考: {message} ({progress}%)")
                                    
                                    elif event_type == 'token':
                                        token = event_data.get('token', '')
                                        print(f"   🔤 Token: {repr(token)}")
                                    
                                    elif event_type == 'next_step':
                                        analysis = event_data.get('analysis', '')
                                        step = event_data.get('step', {})
                                        confidence = event_data.get('confidence', 0)
                                        
                                        print(f"\n   📋 分析结果:")
                                        print(f"      {analysis}")
                                        print(f"\n   ⏭️  下一步建议:")
                                        print(f"      描述: {step.get('description', '')}")
                                        print(f"      命令: {step.get('command', '')}")
                                        print(f"      类型: {step.get('execution_type', '')}")
                                        print(f"      提示: {step.get('tips', '')}")
                                        print(f"      置信度: {confidence}")
                                    
                                    elif event_type == 'complete':
                                        print(f"   ✅ 完成: {event_data.get('message', '')}")
                                        break
                                    
                                    elif event_type == 'error':
                                        print(f"   ❌ 错误: {event_data.get('message', '')}")
                                        break
                                        
                                except json.JSONDecodeError as e:
                                    print(f"   ⚠️  JSON解析错误: {e}")
                                    print(f"      原始数据: {data}")
            else:
                print(f"❌ 流式请求失败: {stream_response.text}")
        else:
            print(f"❌ 会话创建失败")
            
    except Exception as e:
        print(f"❌ 测试异常: {str(e)}")

if __name__ == "__main__":
    test_diagnosis_flow()