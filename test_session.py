import requests
import json

# 测试创建会话
session_data = {
    "problem_description": "网络连接问题测试",
    "priority": "high"
}

try:
    response = requests.post(
        "http://localhost:8000/api/v1/diagnosis/sessions",
        json=session_data,
        timeout=10
    )
    
    if response.status_code == 200:
        session = response.json()
        print(f"✅ 会话创建成功!")
        print(f"会话ID: {session['id']}")
        print(f"状态: {session['status']}")
        print(f"描述: {session['problem_description']}")
        print(f"优先级: {session['priority']}")
    else:
        print(f"❌ 创建会话失败: {response.status_code}")
        print(f"错误内容: {response.text}")
        
except Exception as e:
    print(f"❌ 请求失败: {e}")