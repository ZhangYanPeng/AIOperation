#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重新上传网站诊断文档到知识库
"""
import requests
import json
import os

def upload_web_diagnosis_document():
    """上传网站诊断文档"""
    upload_url = "http://localhost:8003/api/v1/knowledge/documents"
    
    # 读取文档内容
    file_path = r"d:\WorkSpace\AIOperation\knowledge_base\troubleshooting\web_site_diagnosis_example.md"
    
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 准备上传数据
    upload_data = {
        "title": "Web网站故障排查知识库",
        "content": content,
        "category": "troubleshooting",
        "tags": ["网站故障", "诊断", "排查", "网站访问", "DNS", "网络连通性"],
        "file_name": "web_site_diagnosis_example.md"
    }
    
    print(f"📤 开始上传网站诊断文档...")
    print(f"文档标题: {upload_data['title']}")
    print(f"文档长度: {len(content)} 字符")
    print(f"分类: {upload_data['category']}")
    print(f"标签: {', '.join(upload_data['tags'])}")
    
    try:
        # 发送上传请求
        response = requests.post(upload_url, json=upload_data, timeout=60)
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                doc_id = result.get('data', {}).get('document_id')
                print(f"✅ 文档上传成功!")
                print(f"文档ID: {doc_id}")
                print(f"状态: 文档正在进行AI分析和向量化处理...")
                print(f"预计处理时间: 30-60秒")
                return doc_id
            else:
                print(f"❌ 上传失败: {result.get('message', '未知错误')}")
        else:
            print(f"❌ 上传请求失败: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ 上传异常: {str(e)}")
    
    return None

def test_search_after_upload(doc_id, wait_time=30):
    """等待处理完成后测试搜索"""
    import time
    
    print(f"\n⏳ 等待 {wait_time} 秒，让文档完成AI分析和向量化...")
    time.sleep(wait_time)
    
    # 测试搜索
    search_url = "http://localhost:8003/api/v1/knowledge/documents/search"
    
    test_queries = [
        "我无法访问www.baidu.com这个网站",
        "网站打不开",
        "DNS解析失败",
        "网站故障"
    ]
    
    print(f"\n🔍 开始测试搜索功能...")
    
    for query in test_queries:
        print(f"\n测试查询: '{query}'")
        try:
            search_response = requests.post(
                search_url,
                json={
                    "query": query,
                    "max_results": 3,
                    "min_similarity": 0.0
                },
                timeout=30
            )
            
            if search_response.status_code == 200:
                search_data = search_response.json()
                results = search_data.get('data', {}).get('results', [])
                
                print(f"  搜索结果数量: {len(results)}")
                
                # 检查是否找到我们上传的文档
                found_our_doc = False
                for result in results:
                    if result.get('id') == doc_id or '网站故障排查' in result.get('title', ''):
                        found_our_doc = True
                        print(f"  ✅ 找到目标文档: {result.get('title')} (相似度: {result.get('similarity_score', 0):.4f})")
                        break
                
                if not found_our_doc and results:
                    print(f"  ❌ 未找到目标文档，但有其他结果:")
                    for i, result in enumerate(results[:2]):
                        print(f"    结果 {i+1}: {result.get('title')} (相似度: {result.get('similarity_score', 0):.4f})")
                elif not results:
                    print(f"  ❌ 无搜索结果")
                    
            else:
                print(f"  ❌ 搜索失败: HTTP {search_response.status_code}")
                
        except Exception as e:
            print(f"  ❌ 搜索异常: {str(e)}")

if __name__ == "__main__":
    doc_id = upload_web_diagnosis_document()
    
    if doc_id:
        test_search_after_upload(doc_id, wait_time=60)
    else:
        print(f"\n❌ 文档上传失败，无法进行搜索测试")