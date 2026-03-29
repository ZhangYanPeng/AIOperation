#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查知识库状态和文档处理情况
"""
import asyncio
import httpx
import json

KNOWLEDGE_API_BASE = "http://localhost:8003"

async def check_knowledge_status():
    """检查知识库状态"""
    print("=== 检查知识库服务状态 ===")
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. 检查服务健康状态
            print("1. 检查服务健康状态...")
            health_response = await client.get(f"{KNOWLEDGE_API_BASE}/health")
            print(f"健康状态: {health_response.status_code} - {health_response.text}")
            
            # 2. 获取所有文档
            print("\n2. 获取所有文档...")
            docs_response = await client.get(f"{KNOWLEDGE_API_BASE}/api/v1/knowledge/documents")
            docs_data = docs_response.json()
            print(f"文档数量: {len(docs_data.get('documents', []))}")
            
            # 3. 查找 web_site_diagnosis_example.md 文档
            print("\n3. 查找网站诊断文档...")
            web_diagnosis_doc = None
            for doc in docs_data.get('documents', []):
                if 'web_site_diagnosis' in doc.get('title', '').lower() or 'web_site_diagnosis' in doc.get('filename', '').lower():
                    web_diagnosis_doc = doc
                    print(f"找到文档: {doc['title']} (ID: {doc['id']})")
                    print(f"状态: {doc.get('status', 'unknown')}")
                    print(f"上传时间: {doc.get('created_at', 'unknown')}")
                    break
            
            if not web_diagnosis_doc:
                print("❌ 未找到网站诊断相关文档")
                return
            
            # 4. 测试搜索功能
            print("\n4. 测试搜索功能...")
            search_queries = [
                "我无法访问www.baidu.com这个网站",
                "网站访问",
                "百度",
                "baidu",
                "网站故障"
            ]
            
            for query in search_queries:
                print(f"\n搜索查询: '{query}'")
                try:
                    search_response = await client.post(
                        f"{KNOWLEDGE_API_BASE}/api/v1/knowledge/documents/search",
                        json={
                            "query": query,
                            "max_results": 3,
                            "min_similarity": 0.0
                        }
                    )
                    search_data = search_response.json()
                    print(f"搜索状态: {search_response.status_code}")
                    
                    if search_response.status_code == 200:
                        results = search_data.get('results', [])
                        print(f"搜索结果数量: {len(results)}")
                        for i, result in enumerate(results[:2]):
                            print(f"  结果 {i+1}: {result.get('title', 'No title')} (相似度: {result.get('similarity', 0):.3f})")
                    else:
                        print(f"搜索失败: {search_data}")
                        
                except Exception as e:
                    print(f"搜索异常: {str(e)}")
                    
    except Exception as e:
        print(f"检查过程异常: {str(e)}")

if __name__ == "__main__":
    asyncio.run(check_knowledge_status())