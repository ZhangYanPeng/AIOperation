#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速检查文档状态和测试搜索
"""
import requests
import json

def quick_test():
    """快速测试知识库搜索"""
    
    # 1. 检查文档状态
    print("=== 检查文档状态 ===")
    try:
        response = requests.get("http://localhost:8003/api/v1/knowledge/documents", timeout=10)
        if response.status_code == 200:
            data = response.json()
            documents = data.get('data', {}).get('documents', [])
            print(f"知识库中有 {len(documents)} 个文档:")
            
            for doc in documents:
                print(f"  - {doc.get('title', 'N/A')} (状态: {doc.get('status', 'N/A')})")
        else:
            print(f"获取文档列表失败: {response.status_code}")
    except Exception as e:
        print(f"检查文档状态异常: {e}")
    
    # 2. 测试搜索
    print(f"\n=== 测试搜索功能 ===")
    
    search_queries = [
        "我无法访问www.baidu.com这个网站",
        "网站打不开",
        "百度访问不了",
    ]
    
    for query in search_queries:
        print(f"\n🔍 测试查询: '{query}'")
        try:
            response = requests.post(
                "http://localhost:8003/api/v1/knowledge/documents/search",
                json={
                    "query": query,
                    "max_results": 3,
                    "min_similarity": 0.0
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('data', {}).get('results', [])
                
                print(f"  搜索结果数量: {len(results)}")
                
                if results:
                    for i, result in enumerate(results):
                        title = result.get('title', 'N/A')
                        similarity = result.get('similarity_score', 0)
                        
                        print(f"    结果 {i+1}: {title} (相似度: {similarity:.4f})")
                        
                        if '故障' in title or 'web_site' in result.get('file_name', '').lower():
                            print(f"    ✅ 找到目标文档!")
                else:
                    print(f"    ❌ 无搜索结果")
            else:
                print(f"    ❌ 搜索失败: {response.status_code}")
                print(f"    响应: {response.text[:200]}")
                
        except Exception as e:
            print(f"    ❌ 搜索异常: {e}")

if __name__ == "__main__":
    quick_test()