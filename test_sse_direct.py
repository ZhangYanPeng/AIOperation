"""
直接测试SSE流式响应
"""
import requests
import json

def test_sse_stream():
    url = "http://localhost:8001/api/v1/diagnosis/sessions/test-session-123/stream"
    payload = {
        "message": "www.sdt.com无法访问",
        "message_type": "user"
    }
    
    print(f"📡 发送请求到: {url}")
    print(f"📦 请求数据: {payload}")
    print("\n" + "="*60)
    print("开始接收SSE流式响应:")
    print("="*60 + "\n")
    
    response = requests.post(
        url,
        json=payload,
        headers={"Accept": "text/event-stream"},
        stream=True,  # 关键：启用流式模式
        timeout=300
    )
    
    print(f"✅ 响应状态码: {response.status_code}")
    print(f"📋 响应头: {dict(response.headers)}\n")
    
    if response.status_code != 200:
        print(f"❌ 请求失败: {response.text}")
        return
    
    # 逐行读取SSE流
    event_count = 0
    current_event = None
    
    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue
            
        print(f"📥 收到行: {repr(line)}")
        
        # 解析SSE格式
        if line.startswith(':'):
            # 注释行（心跳）
            print(f"💓 心跳: {line}")
        elif line.startswith('event: '):
            current_event = line[7:].strip()
            print(f"📌 事件类型: {current_event}")
        elif line.startswith('data: '):
            data = line[6:]
            if data == '[DONE]':
                print("🏁 收到完成信号")
                break
            try:
                event_data = json.loads(data)
                event_count += 1
                print(f"\n{'='*60}")
                print(f"📦 事件 #{event_count} ({current_event or event_data.get('type', '未知')})")
                print(f"{'='*60}")
                print(json.dumps(event_data, ensure_ascii=False, indent=2))
                print(f"{'='*60}\n")
            except json.JSONDecodeError as e:
                print(f"❌ JSON解析失败: {e}")
                print(f"   原始数据: {data}")
    
    print(f"\n✅ 总共收到 {event_count} 个事件")

if __name__ == "__main__":
    test_sse_stream()
