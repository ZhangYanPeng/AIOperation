#!/usr/bin/env python3
"""
Ollama 服务快速测试脚本
用于验证 Ollama 服务和模型是否正常工作
"""
import requests
import json
import time


def test_basic_connection():
    """测试基本连接"""
    print("📡 测试 1: 基本连接测试")
    print("-" * 60)
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print("✅ 连接成功")
            data = response.json()
            models = data.get("models", [])
            print(f"✅ 已安装 {len(models)} 个模型:")
            for model in models:
                name = model.get("name", "unknown")
                size_gb = model.get("size", 0) / (1024**3)
                print(f"   - {name} ({size_gb:.2f} GB)")
            return True
        else:
            print(f"❌ 连接失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 连接异常: {e}")
        return False


def test_simple_generation():
    """测试简单文本生成"""
    print("\n📝 测试 2: 简单文本生成测试")
    print("-" * 60)
    
    try:
        payload = {
            "model": "qwen2:7b",
            "prompt": "请用一句话介绍你自己",
            "stream": False
        }
        
        print("发送请求...")
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=60
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            generated_text = data.get("response", "")
            
            print(f"✅ 生成成功 (耗时: {elapsed:.2f} 秒)")
            print(f"\n生成的文本:")
            print("-" * 60)
            print(generated_text)
            print("-" * 60)
            
            # 显示性能指标
            total_duration = data.get("total_duration", 0) / 1e9
            load_duration = data.get("load_duration", 0) / 1e9
            eval_count = data.get("eval_count", 0)
            
            print(f"\n性能指标:")
            print(f"  总耗时: {total_duration:.2f} 秒")
            print(f"  加载耗时: {load_duration:.2f} 秒")
            print(f"  生成 Token 数: {eval_count}")
            
            if eval_count > 0:
                tokens_per_second = eval_count / total_duration
                print(f"  生成速度: {tokens_per_second:.2f} tokens/秒")
            
            return True
        else:
            print(f"❌ 生成失败: HTTP {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时（模型可能正在加载，请稍后重试）")
        return False
    except Exception as e:
        print(f"❌ 生成异常: {e}")
        return False


def test_streaming_generation():
    """测试流式生成"""
    print("\n🌊 测试 3: 流式生成测试")
    print("-" * 60)
    
    try:
        payload = {
            "model": "qwen2:7b",
            "prompt": "请列出3种常见的编程语言",
            "stream": True
        }
        
        print("发送流式请求...")
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            stream=True,
            timeout=60
        )
        
        if response.status_code == 200:
            print("✅ 流式连接成功\n")
            print("生成的文本:")
            print("-" * 60)
            
            chunk_count = 0
            full_text = ""
            
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        chunk = data.get("response", "")
                        if chunk:
                            print(chunk, end="", flush=True)
                            full_text += chunk
                            chunk_count += 1
                        
                        if data.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
            
            print("\n" + "-" * 60)
            
            elapsed = time.time() - start_time
            print(f"\n✅ 流式生成成功")
            print(f"  耗时: {elapsed:.2f} 秒")
            print(f"  接收到 {chunk_count} 个数据块")
            print(f"  生成文本长度: {len(full_text)} 字符")
            
            return True
        else:
            print(f"❌ 流式生成失败: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时")
        return False
    except Exception as e:
        print(f"❌ 流式生成异常: {e}")
        return False


def test_chat_endpoint():
    """测试对话接口"""
    print("\n💬 测试 4: 对话接口测试")
    print("-" * 60)
    
    try:
        payload = {
            "model": "qwen2:7b",
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个专业的运维助手。"
                },
                {
                    "role": "user",
                    "content": "如何检查Linux系统的磁盘使用情况？"
                }
            ],
            "stream": False
        }
        
        print("发送对话请求...")
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:11434/api/chat",
            json=payload,
            timeout=60
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            message = data.get("message", {})
            content = message.get("content", "")
            
            print(f"✅ 对话成功 (耗时: {elapsed:.2f} 秒)")
            print(f"\n助手回复:")
            print("-" * 60)
            print(content)
            print("-" * 60)
            
            return True
        else:
            print(f"❌ 对话失败: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时")
        return False
    except Exception as e:
        print(f"❌ 对话异常: {e}")
        return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("🔧 Ollama 服务完整测试套件")
    print("="*60 + "\n")
    
    results = []
    
    # 运行所有测试
    results.append(("基本连接", test_basic_connection()))
    results.append(("简单生成", test_simple_generation()))
    results.append(("流式生成", test_streaming_generation()))
    results.append(("对话接口", test_chat_endpoint()))
    
    # 打印测试总结
    print("\n" + "="*60)
    print("📊 测试总结")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
    
    print("-" * 60)
    print(f"总计: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！Ollama 服务运行正常。")
        return 0
    else:
        print(f"\n⚠️ 有 {total - passed} 项测试失败，请检查服务状态。")
        return 1


if __name__ == "__main__":
    exit(main())
