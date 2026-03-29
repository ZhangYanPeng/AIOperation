#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UI修复验证测试脚本
测试AI诊断界面的状态管理和用户交互功能
"""

import time
import requests
import json
from datetime import datetime

# 测试配置
FRONTEND_URL = "http://localhost:3000"
BACKEND_URL = "http://localhost:8001"
TEST_USER = {
    "username": "admin",
    "password": "admin123"
}

def test_backend_health():
    """测试后端服务健康状态"""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        print(f"✅ 后端服务正常: {response.status_code}")
        return True
    except Exception as e:
        print(f"❌ 后端服务异常: {e}")
        return False

def test_authentication():
    """测试用户认证"""
    try:
        login_data = {
            "username": TEST_USER["username"],
            "password": TEST_USER["password"]
        }
        response = requests.post(f"{BACKEND_URL}/api/v1/auth/login", 
                               json=login_data, timeout=10)
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            print(f"✅ 登录成功，token: {token[:20]}...")
            return token
        else:
            print(f"❌ 登录失败: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ 登录异常: {e}")
        return None

def test_diagnosis_sessions(token):
    """测试诊断会话API"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        
        # 获取会话列表
        response = requests.get(f"{BACKEND_URL}/api/v1/diagnosis/sessions", 
                              headers=headers, timeout=10)
        
        if response.status_code == 200:
            sessions = response.json().get("sessions", [])
            print(f"✅ 会话列表获取成功，共{len(sessions)}个会话")
            return sessions
        else:
            print(f"❌ 会话列表获取失败: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ 会话API异常: {e}")
        return []

def test_stream_chat(token, session_id):
    """测试流式聊天功能"""
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream"
        }
        
        chat_data = {
            "message": "测试消息：网络连接失败，ping不通编号为30的终端",
            "message_type": "user",
            "context": {
                "timestamp": datetime.now().isoformat()
            }
        }
        
        print(f"🧪 开始测试流式聊天，会话ID: {session_id}")
        
        response = requests.post(
            f"{BACKEND_URL}/api/v1/diagnosis/sessions/{session_id}/stream",
            headers=headers,
            json=chat_data,
            stream=True,
            timeout=30
        )
        
        if response.status_code == 200:
            print("✅ 流式聊天连接成功")
            
            event_count = 0
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        event_count += 1
                        data = line_str[6:]
                        if data == '[DONE]':
                            print(f"🏁 流式响应完成，共收到{event_count}个事件")
                            break
                        try:
                            event = json.loads(data)
                            print(f"📦 事件{event_count}: {event.get('type', 'unknown')}")
                        except:
                            pass
                    
                    # 最多处理20个事件，避免测试时间过长
                    if event_count >= 20:
                        print("⏰ 测试事件数量达到上限，停止测试")
                        break
            
            return True
        else:
            print(f"❌ 流式聊天失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 流式聊天异常: {e}")
        return False

def main():
    """主测试流程"""
    print("=" * 60)
    print("🚀 开始UI修复验证测试")
    print("=" * 60)
    
    # 1. 测试后端健康状态
    print("\n1. 检查后端服务状态...")
    if not test_backend_health():
        print("❌ 后端服务不可用，请先启动后端服务")
        return
    
    # 2. 测试认证
    print("\n2. 测试用户认证...")
    token = test_authentication()
    if not token:
        print("❌ 认证失败，无法继续测试")
        return
    
    # 3. 测试会话API
    print("\n3. 测试诊断会话API...")
    sessions = test_diagnosis_sessions(token)
    
    # 4. 创建测试会话（如果没有现有会话）
    if not sessions:
        print("\n4. 创建测试会话...")
        try:
            headers = {"Authorization": f"Bearer {token}"}
            session_data = {
                "problem_description": "UI修复测试会话",
                "context": {"test": True}
            }
            response = requests.post(f"{BACKEND_URL}/api/v1/diagnosis/sessions",
                                   headers=headers, json=session_data, timeout=10)
            if response.status_code == 200:
                session = response.json()
                session_id = session.get("id") or session.get("session_id")
                print(f"✅ 测试会话创建成功: {session_id}")
            else:
                print(f"❌ 创建会话失败: {response.status_code}")
                return
        except Exception as e:
            print(f"❌ 创建会话异常: {e}")
            return
    else:
        session_id = sessions[0].get("id") or sessions[0].get("session_id")
        print(f"📋 使用现有会话: {session_id}")
    
    # 5. 测试流式聊天
    print(f"\n5. 测试流式聊天功能...")
    if test_stream_chat(token, session_id):
        print("✅ 流式聊天测试通过")
    else:
        print("❌ 流式聊天测试失败")
    
    # 6. 前端测试指导
    print("\n" + "=" * 60)
    print("🎯 前端功能测试指导")
    print("=" * 60)
    print(f"1. 访问前端: {FRONTEND_URL}")
    print(f"2. 使用账号登录: {TEST_USER['username']} / {TEST_USER['password']}")
    print("3. 创建或选择诊断会话")
    print("4. 输入测试问题: '网络连接失败，ping不通编号为30的终端'")
    print("5. 观察AI回复过程:")
    print("   - 编辑框应该在AI回复时自动禁用")
    print("   - AI回复完成后编辑框应该自动启用")
    print("   - 如果编辑框仍然禁用，点击'重置'按钮")
    print("6. 验证可以继续输入新的问题")
    
    print("\n✅ 后端测试完成！请继续进行前端测试。")

if __name__ == "__main__":
    main()