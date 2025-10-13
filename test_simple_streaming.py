#!/usr/bin/env python3
"""
简化的流式输出测试
直接测试API端点来验证功能
"""
import asyncio
import httpx
import json
import time

async def test_streaming_api():
    """测试流式API端点"""
    print("🚀 测试流式API端点")
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            
            # 首先检查健康状态
            print("🏥 检查Ollama服务状态...")
            try:
                health_response = await client.get("http://localhost:11434/api/tags")
                if health_response.status_code == 200:
                    print("✅ Ollama服务正常运行")
                else:
                    print(f"❌ Ollama服务异常: {health_response.status_code}")
                    return False
            except Exception as e:
                print(f"❌ 无法连接到Ollama服务: {e}")
                return False
            
            # 测试流式生成
            print("\n🔄 测试流式生成...")
            
            payload = {
                "model": "qwen2:7b",
                "prompt": "请简单介绍一下Python编程语言",
                "stream": True,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 100
                }
            }
            
            start_time = time.time()
            token_count = 0
            
            async with client.stream(
                "POST",
                "http://localhost:11434/api/generate",
                json=payload
            ) as response:
                
                if response.status_code != 200:
                    print(f"❌ 请求失败: {response.status_code}")
                    error_text = await response.aread()
                    print(f"错误内容: {error_text.decode()}")
                    return False
                
                print("✅ 开始接收流式响应...")
                buffer = ""
                
                async for chunk in response.aiter_bytes(chunk_size=1024):
                    if chunk:
                        # 处理字节数据
                        chunk_str = chunk.decode('utf-8', errors='ignore')
                        buffer += chunk_str
                        
                        # 按行处理
                        while '\n' in buffer:
                            line, buffer = buffer.split('\n', 1)
                            line = line.strip()
                            
                            if line:
                                try:
                                    data = json.loads(line)
                                    if "response" in data:
                                        token = data["response"]
                                        if token:  # 只显示非空token
                                            token_count += 1
                                            elapsed = time.time() - start_time
                                            print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{token}'", end='', flush=True)
                                    
                                    if data.get("done", False):
                                        elapsed = time.time() - start_time
                                        print(f"\n✅ 流式生成完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
                                        return True
                                        
                                except json.JSONDecodeError:
                                    # 忽略非JSON行
                                    continue
                
                # 处理最后的缓冲区
                if buffer.strip():
                    try:
                        data = json.loads(buffer.strip())
                        if "response" in data and data["response"]:
                            token_count += 1
                            print(f"📝 Final token: '{data['response']}'")
                    except json.JSONDecodeError:
                        pass
                
                elapsed = time.time() - start_time
                print(f"\n✅ 流式生成完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
                return True
                
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_diagnosis_api():
    """测试诊断API的流式功能"""
    print("\n🚀 测试诊断API流式功能")
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            
            # 创建会话
            print("📝 创建诊断会话...")
            session_response = await client.post(
                "http://localhost:8000/api/v1/diagnosis/sessions",
                json={
                    "problem_description": "测试流式输出功能",
                    "environment_info": {}
                }
            )
            
            if session_response.status_code != 200:
                print(f"❌ 创建会话失败: {session_response.status_code}")
                return False
            
            session_data = session_response.json()
            session_id = session_data["data"]["session_id"]
            print(f"✅ 会话创建成功: {session_id}")
            
            # 测试GET流式端点
            print(f"\n🔄 测试GET流式诊断...")
            
            start_time = time.time()
            token_count = 0
            
            async with client.stream(
                "GET",
                f"http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream",
                params={"message": "我的服务器CPU使用率很高"}
            ) as response:
                
                if response.status_code != 200:
                    print(f"❌ 流式请求失败: {response.status_code}")
                    error_text = await response.aread()
                    print(f"错误内容: {error_text.decode()}")
                    return False
                
                print("✅ 开始接收诊断流式响应...")
                
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]  # 去掉 "data: " 前缀
                        
                        if data_str == "[DONE]":
                            elapsed = time.time() - start_time
                            print(f"\n✅ 诊断流式响应完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
                            return True
                        
                        try:
                            data = json.loads(data_str)
                            chunk_type = data.get('type', 'unknown')
                            
                            if chunk_type == 'token':
                                token = data.get('token', '')
                                if token:
                                    token_count += 1
                                    elapsed = time.time() - start_time
                                    print(f"📝 Token #{token_count} ({elapsed:.2f}s): '{token}'", end='', flush=True)
                            elif chunk_type in ['thinking', 'next_step']:
                                message = data.get('message', data.get('analysis', ''))
                                print(f"\n🤔 {chunk_type}: {message}")
                                
                        except json.JSONDecodeError:
                            # 忽略无法解析的行
                            continue
                
                elapsed = time.time() - start_time
                print(f"\n✅ 诊断流式响应完成，总共{token_count}个token，耗时{elapsed:.2f}秒")
                return True
                
    except Exception as e:
        print(f"❌ 诊断API测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主测试函数"""
    print("🔬 简化的流式输出功能测试")
    print("=" * 50)
    
    # 测试基础Ollama流式功能
    test1_result = await test_streaming_api()
    
    # 测试诊断API流式功能（如果Ollama测试通过）
    test2_result = False
    if test1_result:
        test2_result = await test_diagnosis_api()
    else:
        print("\n⚠️ 跳过诊断API测试，因为基础Ollama流式测试失败")
    
    # 输出结果
    print("\n" + "=" * 50)
    print("🎯 测试结果总结:")
    print(f"  基础Ollama流式: {'✅ 通过' if test1_result else '❌ 失败'}")
    print(f"  诊断API流式: {'✅ 通过' if test2_result else '❌ 失败'}")
    
    if test1_result and test2_result:
        print("\n🎉 流式输出功能测试全部通过！")
        print("✅ requests流式客户端集成成功")
    elif test1_result:
        print("\n✅ 基础流式功能正常，但诊断API可能需要调整")
    else:
        print("\n❌ 基础流式功能存在问题，请检查Ollama服务")
    
    return test1_result


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
        exit(130)
    except Exception as e:
        print(f"\n💥 测试过程中发生错误: {e}")
        exit(1)