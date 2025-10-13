#!/usr/bin/env python3
"""
前后端联调测试脚本
验证统一后端服务的功能
"""
import requests
import json
import time
import sys

def test_health_check():
    """测试健康检查"""
    print("🔍 测试健康检查...")
    try:
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 健康检查通过")
            print(f"   服务: {data['service']}")
            print(f"   版本: {data['version']}")
            print(f"   端口: {data['port']}")
            print(f"   文档数量: {data['documents_count']}")
            return True
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 健康检查失败: {e}")
        return False

def test_knowledge_api():
    """测试知识库API"""
    print("\n🔍 测试知识库API...")
    try:
        # 获取文档列表
        response = requests.get('http://localhost:8000/api/v1/knowledge/documents', timeout=10)
        if response.status_code == 200:
            data = response.json()
            docs_count = data['data']['total']
            print(f"✅ 知识库API正常，共有 {docs_count} 个文档")
            
            # 测试搜索功能
            search_data = {"query": "网站", "max_results": 3}
            search_response = requests.post('http://localhost:8000/api/v1/knowledge/documents/search', json=search_data, timeout=10)
            if search_response.status_code == 200:
                search_result = search_response.json()
                search_count = len(search_result['data']['results'])
                print(f"✅ 知识库搜索正常，找到 {search_count} 个相关文档")
                return True
            else:
                print(f"❌ 知识库搜索失败: {search_response.status_code}")
                return False
        else:
            print(f"❌ 知识库API失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 知识库API失败: {e}")
        return False

def test_diagnosis_api():
    """测试诊断API"""
    print("\n🔍 测试诊断API...")
    try:
        # 创建诊断会话
        session_data = {
            "problem_description": "测试问题：网站无法访问",
            "priority": "medium"
        }
        response = requests.post('http://localhost:8000/api/v1/diagnosis/sessions', json=session_data, timeout=10)
        if response.status_code == 200:
            session = response.json()
            session_id = session['id']
            print(f"✅ 诊断会话创建成功: {session_id}")
            
            # 测试流式诊断
            message_data = {"message": "网站www.example.com无法访问，请帮忙诊断"}
            stream_response = requests.post(f'http://localhost:8000/api/v1/diagnosis/sessions/{session_id}/stream', json=message_data, timeout=15)
            if stream_response.status_code == 200:
                stream_result = stream_response.json()
                print(f"✅ 流式诊断正常")
                print(f"   AI响应: {stream_result['message'][:100]}...")
                
                # 获取会话详情
                detail_response = requests.get(f'http://localhost:8000/api/v1/diagnosis/sessions/{session_id}', timeout=5)
                if detail_response.status_code == 200:
                    detail = detail_response.json()
                    messages_count = len(detail['messages'])
                    print(f"✅ 会话详情获取正常，共 {messages_count} 条消息")
                    return True
                else:
                    print(f"❌ 获取会话详情失败: {detail_response.status_code}")
                    return False
            else:
                print(f"❌ 流式诊断失败: {stream_response.status_code}")
                return False
        else:
            print(f"❌ 创建诊断会话失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 诊断API失败: {e}")
        return False

def test_frontend_config():
    """测试前端配置"""
    print("\n🔍 测试前端配置...")
    try:
        # 读取前端配置文件
        with open('frontend/.env', 'r', encoding='utf-8') as f:
            env_content = f.read()
        
        if 'localhost:8000' in env_content:
            print("✅ 前端.env配置正确，指向8000端口")
        else:
            print("❌ 前端.env配置错误，未指向8000端口")
            return False
            
        # 读取package.json
        with open('frontend/package.json', 'r', encoding='utf-8') as f:
            package_content = f.read()
        
        if 'localhost:8000' in package_content:
            print("✅ 前端package.json代理配置正确，指向8000端口")
            return True
        else:
            print("❌ 前端package.json代理配置错误，未指向8000端口")
            return False
    except Exception as e:
        print(f"❌ 检查前端配置失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 AI运维诊断系统 - 前后端联调测试")
    print("=" * 50)
    
    tests = [
        ("健康检查", test_health_check),
        ("知识库API", test_knowledge_api),
        ("诊断API", test_diagnosis_api),
        ("前端配置", test_frontend_config)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        if test_func():
            passed += 1
        time.sleep(1)  # 间隔1秒
    
    print("\n" + "=" * 50)
    print(f"🎯 测试完成: {passed}/{total} 个测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！前后端联调成功！")
        print("\n📍 访问地址:")
        print("   - 后端API: http://localhost:8000")
        print("   - API文档: http://localhost:8000/docs")
        print("   - 前端页面: http://localhost:3000 (需要启动)")
        return True
    else:
        print("❌ 部分测试失败，请检查问题")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)