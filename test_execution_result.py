#!/usr/bin/env python3
"""
测试执行结果处理修复
"""
import requests
import json
import time

def test_execution_result_processing():
    """测试执行结果处理"""
    print("🚀 开始测试执行结果处理修复...")
    
    # 1. 登录获取token
    login_response = requests.post(
        "http://localhost:8000/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    
    if login_response.status_code != 200:
        print("❌ 登录失败")
        return False
        
    token = login_response.json()['access_token']
    print(f"✅ 登录成功")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # 2. 创建会话
    session_response = requests.post(
        "http://localhost:8000/api/v1/diagnosis/sessions",
        json={"problem_description": "服务器CPU占用率过高"},
        headers=headers
    )
    
    if session_response.status_code != 200:
        print(f"❌ 创建会话失败: {session_response.status_code} - {session_response.text}")
        return False
        
    session_data = session_response.json()
    print(f"会话响应: {json.dumps(session_data, ensure_ascii=False, indent=2)}")
    
    # 兼容不同的响应格式
    session_id = session_data.get('session_id') or session_data.get('id')
    if not session_id:
        print(f"❌ 响应中未找到会话ID: {session_data}")
        return False
        
    print(f"✅ 创建会话成功: {session_id}")
    
    # 3. 第一次请求 - 新问题
    print("\n📝 第一次请求 - 新问题...")
    first_request = {
        "message": "服务器CPU占用率过高", 
        "message_type": "user",
        "context": {
            "timestamp": "2025-10-08T15:30:00.000Z",
            "is_execution_result": False
        }
    }
    
    print(f"发送请求：{json.dumps(first_request, ensure_ascii=False, indent=2)}")
    
    response1 = requests.post(
        f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
        json=first_request,
        headers=headers,
        timeout=180  # 增加到3分钟超时
    )
    
    print(f"第一次响应状态: {response1.status_code}")
    print(f"第一次响应头: {dict(response1.headers)}")
    
    if response1.status_code == 200:
        print("✅ 第一次请求成功，系统返回步骤建议")
        content = response1.text
        print(f"第一次响应内容（前500字符）：{content[:500]}")
        
        # 检查是否是我们期望的格式
        if "next_step" in content:
            print("✅ 包含next_step格式（新格式）")
        elif "下一步操作" in content:
            print("✅ 包含步骤指导（旧兼容格式）")
        elif "event: token" in content:
            print("❌ 仍然是旧的token流格式")
        else:
            print("⚠️ 未知响应格式")
    else:
        print(f"❌ 第一次请求失败: {response1.text}")
        return False
    
    time.sleep(2)  # 等待处理完成
    
    # 4. 第二次请求 - 执行结果
    print("\n📊 第二次请求 - 执行结果...")
    second_request = {
        "message": "占用最高的进程只占用了3%", 
        "message_type": "execution_result",
        "context": {
            "timestamp": "2025-10-08T15:31:00.000Z",
            "is_execution_result": True,
            "session_context": {
                "step_count": 1,
                "original_problem": "服务器CPU占用率过高",
                "previous_steps": [
                    {
                        "step_number": 1,
                        "description": "检查系统进程CPU使用情况",
                        "action": "执行top命令查看进程",
                        "timestamp": int(time.time() * 1000)
                    }
                ]
            }
        }
    }
    
    response2 = requests.post(
        f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
        json=second_request,
        headers=headers,
        timeout=180  # 增加到3分钟超时
    )
    
    print(f"第二次响应状态: {response2.status_code}")
    if response2.status_code == 200:
        content = response2.text
        print("✅ 第二次请求成功")
        
        # 检查是否基于执行结果生成了新的步骤
        if "基于执行结果" in content or "下一步" in content:
            print("🎉 成功！系统基于执行结果生成了新的建议")
            print("📄 响应内容预览:")
            # 简化显示内容
            lines = content.split('\n')[:10]
            for line in lines:
                if line.strip():
                    print(f"   {line[:80]}...")
            return True
        else:
            print("❌ 失败：系统未基于执行结果生成新建议")
            print("📄 完整响应:")
            print(content[:500])
            return False
    else:
        print(f"❌ 第二次请求失败: {response2.text}")
        return False

if __name__ == "__main__":
    success = test_execution_result_processing()
    if success:
        print("\n🎉 测试成功！执行结果处理修复生效")
    else:
        print("\n❌ 测试失败，需要进一步调试")