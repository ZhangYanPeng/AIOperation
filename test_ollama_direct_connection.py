#!/usr/bin/env python3
"""
测试Ollama直接连接
"""
import asyncio
import requests
import json
import time


def test_ollama_simple():
    """简单测试Ollama连接"""
    print("🔍 开始测试Ollama连接...")
    
    try:
        # 设置全局默认超时
        timeout_config = (10, 60)  # (连接超时, 读取超时)
        # 1. 测试健康检查
        print("1. 测试API tags...")
        response = requests.get("http://localhost:11434/api/tags", timeout=timeout_config)
        if response.status_code == 200:
            data = response.json()
            models = data.get("models", [])
            print(f"✅ API tags成功，找到{len(models)}个模型:")
            for model in models:
                print(f"   - {model.get('name', 'unknown')}")
        else:
            print(f"❌ API tags失败: {response.status_code}")
            return False
            
        # 2. 测试简单生成（非流式）
        print("\n2. 测试非流式生成...")
        payload = {
            "model": "qwen2:7b",
            "prompt": "说一句问候语",
            "stream": False
        }
        
        start_time = time.time()
        response = requests.post("http://localhost:11434/api/generate", json=payload, timeout=timeout_config)
        end_time = time.time()
            
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 非流式生成成功，用时: {end_time - start_time:.2f}s")
            print(f"   响应: {data.get('response', '')[:100]}...")
        else:
            print(f"❌ 非流式生成失败: {response.status_code}")
            print(f"   错误: {response.text}")
            return False
            
        # 3. 测试流式生成
        print("\n3. 测试流式生成...")
        payload["stream"] = True
        
        start_time = time.time()
        response = requests.post("http://localhost:11434/api/generate", json=payload, timeout=timeout_config, stream=True)
        
        if response.status_code == 200:
            print("✅ 流式响应开始...")
            token_count = 0
            first_token_time = None
            
            for line in response.iter_lines(decode_unicode=True):
                if line.strip():
                    try:
                        data = json.loads(line)
                        if "response" in data and data["response"]:
                            token_count += 1
                            if first_token_time is None:
                                first_token_time = time.time()
                                print(f"🔥 首个token用时: {first_token_time - start_time:.2f}s")
                            
                            print(f"Token {token_count}: '{data['response'][:10]}...'")
                        
                        if data.get("done", False):
                            total_time = time.time() - start_time
                            print(f"✅ 流式生成完成，总用时: {total_time:.2f}s，token数: {token_count}")
                            break
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析错误: {e}")
                        continue
        else:
            print(f"❌ 流式生成失败: {response.status_code}")
            print(f"   错误: {response.text}")
            return False
            
        print("\n🎉 所有测试通过！Ollama连接正常")
        return True
        
    except requests.exceptions.Timeout as e:
        print(f"❌ 连接超时: {e}")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"❌ 连接错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


if __name__ == "__main__":
    test_ollama_simple()