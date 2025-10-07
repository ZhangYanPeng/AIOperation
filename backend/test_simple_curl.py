#!/usr/bin/env python3
"""简单测试Ollama响应时间"""

import requests
import json
import time

def test_simple_request():
    """测试简单请求响应时间"""
    print("🔍 测试Ollama简单请求...")
    
    payload = {
        "model": "qwen2:7b",
        "prompt": "Hello",
        "stream": False
    }
    
    start_time = time.time()
    print(f"📞 发送请求时间: {start_time}")
    
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=120
        )
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        print(f"📊 响应状态: {response.status_code}")
        print(f"⏱️ 总耗时: {elapsed:.2f}秒")
        
        if response.status_code == 200:
            data = response.json()
            print(f"📝 响应长度: {len(data.get('response', ''))}")
            print(f"🔢 总token数: {data.get('eval_count', 0)}")
            print(f"⚡ Token生成速度: {data.get('eval_count', 0) / elapsed:.2f} tokens/s")
        else:
            print(f"❌ 请求失败: {response.text}")
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")

if __name__ == "__main__":
    test_simple_request()