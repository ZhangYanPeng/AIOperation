#!/usr/bin/env python3
"""
测试文档结构，检查Elasticsearch中的数据格式
"""
import asyncio
from elasticsearch_simple_client import get_elasticsearch_client

async def check_documents():
    """检查文档结构"""
    print("🔍 正在检查Elasticsearch中的文档结构...")
    
    try:
        client = await get_elasticsearch_client()
        
        # 1. 搜索web_site_diagnosis_example.md
        print("\n=== 搜索 'web_site_diagnosis_example' ===")
        results = await client.search_similar('web_site_diagnosis_example', max_results=5, min_score=0.1)
        print(f"找到 {len(results)} 个搜索结果")
        
        for i, result in enumerate(results):
            print(f"\n结果 {i+1}:")
            print(f"  所有键: {list(result.keys())}")
            print(f"  document_id: {result.get('document_id', 'NOT_FOUND')}")
            print(f"  filename: {result.get('filename', 'NOT_FOUND')}")
            print(f"  title: {result.get('title', 'NOT_FOUND')}")
            print(f"  category: {result.get('category', 'NOT_FOUND')}")
            print(f"  similarity_score: {result.get('similarity_score', 0)}")
            
            # 检查是否有其他可能包含ID的字段
            for key, value in result.items():
                if 'id' in key.lower():
                    print(f"  {key}: {value}")
        
        # 2. 获取所有文档
        print("\n=== 获取所有文档 ===")
        all_docs = await client.get_documents()
        print(f"数据库中共有 {len(all_docs)} 个文档")
        
        for i, doc in enumerate(all_docs[:3]):  # 只显示前3个
            print(f"\n文档 {i+1}:")
            print(f"  所有键: {list(doc.keys())}")
            if 'filename' in doc:
                print(f"  filename: {doc['filename']}")
            if 'title' in doc:
                print(f"  title: {doc['title']}")
            if 'document_id' in doc:
                print(f"  document_id: {doc['document_id']}")
        
        # 3. 检查是否有web_site_diagnosis_example.md文档
        print("\n=== 查找包含'web_site_diagnosis_example'的文档 ===")
        for doc in all_docs:
            filename = doc.get('filename', '')
            title = doc.get('title', '')
            if 'web_site_diagnosis_example' in filename or 'web_site_diagnosis_example' in title:
                print(f"找到匹配文档:")
                print(f"  filename: {filename}")
                print(f"  title: {title}")
                print(f"  document_id: {doc.get('document_id', 'NOT_FOUND')}")
                print(f"  所有键: {list(doc.keys())}")
                break
        else:
            print("❌ 没有找到包含'web_site_diagnosis_example'的文档")
            
    except Exception as e:
        print(f"❌ 检查过程中出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_documents())