#!/usr/bin/env python3
"""
简单测试知识库是否有文档
"""
import requests
import json

def test_knowledge_base():
    """测试知识库"""
    print("🔍 测试知识库服务")
    
    try:
        # 1. 健康检查
        print("\n1. 健康检查")
        response = requests.get("http://localhost:8003/health", timeout=5)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            health = response.json()
            print(f"文档数量: {health.get('documents_count', 0)}")
        
        # 2. 获取文档列表
        print("\n2. 获取文档列表")
        response = requests.get("http://localhost:8003/api/v1/knowledge/documents", timeout=5)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            documents = result.get("data", {}).get("documents", [])
            print(f"文档数量: {len(documents)}")
            for i, doc in enumerate(documents[:3]):
                print(f"  {i+1}. {doc.get('title', '未知标题')} (ID: {doc.get('id', '')[:8]}...)")
        
        # 3. 测试搜索
        print("\n3. 测试搜索功能")
        search_data = {
            "query": "网站无法访问",
            "max_results": 5,
            "min_similarity": 0.0
        }
        response = requests.post(
            "http://localhost:8003/api/v1/knowledge/documents/search",
            json=search_data,
            timeout=10
        )
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            documents = result.get("data", {}).get("documents", [])
            print(f"搜索结果: {len(documents)} 个文档")
        else:
            print(f"错误: {response.text}")
            
    except Exception as e:
        print(f"❌ 异常: {e}")

if __name__ == "__main__":
    test_knowledge_base()