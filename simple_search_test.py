#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试知识库搜索功能
"""
import requests
import json

def test_search():
    url = "http://localhost:8003/api/v1/knowledge/documents/search"
    
    # 测试查询
    query = "我无法访问www.baidu.com这个网站"
    
    payload = {
        "query": query,
        "max_results": 5,
        "min_similarity": 0.0
    }
    
    print(f"测试查询: {query}")
    print(f"请求URL: {url}")
    print(f"请求数据: {json.dumps(payload, ensure_ascii=False)}")
    
    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            results = data.get('results', [])
            print(f"\n搜索结果数量: {len(results)}")
            
            for i, result in enumerate(results):
                print(f"\n结果 {i+1}:")
                print(f"  标题: {result.get('title', 'N/A')}")
                print(f"  相似度: {result.get('similarity', 0):.4f}")
                print(f"  内容预览: {result.get('content', '')[:200]}...")
        
    except Exception as e:
        print(f"请求异常: {str(e)}")

if __name__ == "__main__":
    test_search()