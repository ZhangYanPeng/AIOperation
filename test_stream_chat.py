#!/usr/bin/env python3
"""
流式聊天API测试
"""
import requests
import json

def test_stream_chat():
    """测试流式聊天API"""
    print("🚀 测试流式聊天API...")
    
    # 1. 先登录获取token
    login_response = requests.post(
        "http://localhost:8001/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    
    if login_response.status_code != 200:
        print("❌ 登录失败")
        return False
        
    token = login_response.json()['access_token']
    print(f"✅ 登录成功，获取token")
    
    # 2. 测试流式聊天
    stream_url = "http://localhost:8001/api/v1/diagnosis/sessions/session-002/stream"
    stream_data = {
        "message": "服务器响应很慢，请帮我诊断一下原因",
        "message_type": "user",
        "context": {
            "timestamp": "2025-10-08T14:00:00.000Z"
        }
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
        "Accept": "text/event-stream"
    }
    
    print(f"📤 发送流式请求到: {stream_url}")
    print(f"📦 请求数据: {json.dumps(stream_data, indent=2, ensure_ascii=False)}")
    
    try:
        response = requests.post(
            stream_url,
            json=stream_data,
            headers=headers,
            stream=True,
            timeout=30
        )
        
        print(f"📊 响应状态: {response.status_code}")
        print(f"📋 响应头: {dict(response.headers)}")
        
        if response.status_code == 200:
            print("✅ 开始接收流式数据...")
            
            token_count = 0
            for line in response.iter_lines(decode_unicode=True):
                if line.startswith('data: '):
                    data_str = line[6:]  # 移除 "data: " 前缀
                    
                    if data_str == '[DONE]':
                        print("🏁 流式响应完成")
                        break
                        
                    try:
                        data = json.loads(data_str)
                        if data['type'] == 'thinking':
                            print(f"🤔 思考: {data['message']}")
                        elif data['type'] == 'token':
                            token_count += 1
                            if token_count <= 10 or token_count % 20 == 0:
                                print(f"📝 Token #{token_count}: '{data['token']}'")
                        elif data['type'] == 'complete':
                            print(f"✅ 完成: {data['message']}")
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析失败: {e}")
                        
            print(f"📊 总共接收到 {token_count} 个token")
            return True
        else:
            print(f"❌ 流式请求失败: {response.status_code}")
            print(f"错误响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 流式请求异常: {e}")
        return False

def test_session_detail():
    """测试会话详情API"""
    print("\n🔍 测试会话详情API...")
    
    try:
        response = requests.get(
            "http://localhost:8001/api/v1/diagnosis/sessions/session-002",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ 会话详情获取成功")
            print(f"📊 会话信息: {data['session']['id']} - {data['session']['problem_description']}")
            print(f"📝 消息数量: {len(data['messages'])}")
            return True
        else:
            print(f"❌ 会话详情获取失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 会话详情API异常: {e}")
        return False

def main():
    print("🧪 流式聊天功能测试")
    print("=" * 50)
    
    results = {
        "会话详情API": test_session_detail(),
        "流式聊天API": test_stream_chat()
    }
    
    print("\n" + "=" * 50)
    print("📊 测试结果:")
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 所有流式聊天测试通过！")
        print("\n📱 现在前端应该可以正常进行流式对话了！")
        print("🔗 访问前端: http://localhost:3000")
        print("🔐 使用账号: admin / admin123")
        print("💬 点击会话后即可开始对话")
    else:
        print("\n⚠️ 部分测试失败，请检查相关配置")
    
    return all_passed

if __name__ == "__main__":
    main()