"""测试SSE流式响应"""
import requests
import json
import time

def test_sse_stream():
    """测试SSE流式响应"""
    
    # 1. 创建会话
    print("📝 创建会话...")
    create_response = requests.post(
        "http://localhost:8000/api/v1/diagnosis/sessions",
        json={"problem_description": "我打不开www.sdt.com"}
    )
    
    if not create_response.ok:
        print(f"❌ 创建会话失败: {create_response.status_code}")
        print(create_response.text)
        return
    
    session = create_response.json()
    session_id = session.get('id')
    print(f"✅ 会话已创建: {session_id}")
    
    # 2. 发送流式请求
    print("\n🌊 发送流式请求...")
    print(f"URL: http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream")
    
    stream_response = requests.post(
        f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
        json={
            "message": "我打不开www.sdt.com",
            "message_type": "user"
        },
        headers={
            "Accept": "text/event-stream"
        },
        stream=True,  # 关键：启用流式响应
        timeout=30
    )
    
    print(f"📊 响应状态: {stream_response.status_code}")
    print(f"📋 响应头:")
    for key, value in stream_response.headers.items():
        print(f"   {key}: {value}")
    
    if not stream_response.ok:
        print(f"❌ 请求失败: {stream_response.status_code}")
        print(stream_response.text)
        return
    
    print("\n📡 开始读取流式数据...\n")
    
    event_count = 0
    current_event = ''
    buffer = ''
    
    start_time = time.time()
    last_data_time = start_time
    
    # 逐行读取
    try:
        for line in stream_response.iter_lines(decode_unicode=True):
            current_time = time.time()
            
            # 更新最后收到数据的时间
            if line:
                last_data_time = current_time
            
            # 检查超时（10秒没收到数据）
            if current_time - last_data_time > 10:
                print(f"\n⏰ 超过10秒没有收到数据，停止接收")
                break
            
            # 忽略空行和心跳
            if not line or line.strip() == '' or line.startswith(':'):
                continue
            
            elapsed = current_time - start_time
            
            if line.startswith('event: '):
                current_event = line[7:].strip()
                print(f"[{elapsed:.2f}s] 📌 事件类型: {current_event}")
            
            elif line.startswith('data: '):
                data = line[6:]
                
                if data == '[DONE]':
                    print(f"[{elapsed:.2f}s] 🏁 收到完成信号")
                    break
                
                try:
                    event = json.loads(data)
                    event_count += 1
                    
                    event_type = event.get('type', current_event or '未知')
                    print(f"[{elapsed:.2f}s] 📦 事件 #{event_count} ({event_type}):")
                    print(f"     {json.dumps(event, ensure_ascii=False, indent=2)}")
                    print()
                    
                except json.JSONDecodeError:
                    print(f"[{elapsed:.2f}s] ⚠️  非JSON数据: {data[:100]}...")
    
    except KeyboardInterrupt:
        print("\n⚠️  用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    
    total_time = time.time() - start_time
    print(f"\n✅ 测试完成")
    print(f"   总耗时: {total_time:.2f}秒")
    print(f"   收到事件数: {event_count}")

if __name__ == "__main__":
    test_sse_stream()
