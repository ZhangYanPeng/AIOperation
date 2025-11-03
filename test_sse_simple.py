#!/usr/bin/env python3
"""直接测试SSE端点"""
import requests
import json
import time

# 创建会话
print("创建测试会话...")
create_resp = requests.post("http://localhost:8000/api/v1/diagnosis/sessions", json={
    "problem_description": "SSE测试会话",
    "target_system": "test"
})
session_data = create_resp.json()
print(f"会话响应: {session_data}")
session_id = session_data.get('session_id') or session_data.get('id')
print(f"✅ 会话ID: {session_id}")

# 测试SSE流
print(f"\n测试SSE端点...")
url = f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream"
print(f"URL: {url}")

payload = {
    "message": "测试消息",
    "message_type": "user"
}

headers = {
    "Content-Type": "application/json",
    "Accept": "text/event-stream",
    "Cache-Control": "no-cache"
}

print(f"Headers: {json.dumps(headers, indent=2)}")
print(f"Payload: {json.dumps(payload, indent=2)}")

print(f"\n发送POST请求并监听流...")
start_time = time.time()

try:
    with requests.post(url, json=payload, headers=headers, stream=True, timeout=30) as response:
        print(f"✅ 响应状态: {response.status_code}")
        print(f"✅ Content-Type: {response.headers.get('Content-Type')}")
        print(f"\n接收到的数据流:")
        print("-" * 60)
        
        line_count = 0
        for line in response.iter_lines(decode_unicode=True):
            elapsed = time.time() - start_time
            if line:
                line_count += 1
                print(f"[{elapsed:.2f}s] {line}")
            
            # 10秒后或20行后停止
            if elapsed > 10 or line_count > 20:
                print(f"\n已接收{line_count}行数据，停止测试")
                break
        
        print("-" * 60)
        if line_count == 0:
            print("❌ 错误：没有接收到任何数据！")
        else:
            print(f"✅ 总共接收了 {line_count} 行数据")

except requests.exceptions.Timeout:
    print("❌ 请求超时")
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()
