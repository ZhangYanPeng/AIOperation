#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上传网站诊断文档到知识库 (端口8000)
"""
import requests
import json

def upload_web_diagnosis_doc():
    """上传网站诊断文档"""
    
    # 读取文档内容
    doc_path = "knowledge_base/troubleshooting/web_site_diagnosis_example.md"
    
    try:
        with open(doc_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"❌ 文件不存在: {doc_path}")
        return None
    
    # 准备上传数据
    upload_data = {
        "title": "Web网站故障排查知识库",
        "content": content,
        "category": "troubleshooting", 
        "tags": ["网站故障", "诊断", "排查", "网站访问", "DNS", "网络连通性"],
        "author": "系统管理员",
        "source": "运维知识库",
        "priority": "high"
    }
    
    # 上传到8000端口
    upload_url = "http://localhost:8000/api/v1/knowledge/documents"
    
    print("📤 开始上传网站诊断文档...")
    print(f"文档标题: {upload_data['title']}")
    print(f"文档长度: {len(content)} 字符")
    print(f"分类: {upload_data['category']}")
    print(f"标签: {', '.join(upload_data['tags'])}")
    
    try:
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
    search_url = "http://localhost:8000/api/v1/knowledge/documents/search"
    
    test_queries = [
        "我无法访问www.baidu.com这个网站",
        "网站打不开",
        "DNS解析失败",
        "网站故障排查"
    ]
    
    for query in test_queries:
        print(f"\n🔍 测试搜索: {query}")
        
        search_data = {
            "query": query,
            "max_results": 3,
            "min_similarity": 0.0
        }
        
        try:
            response = requests.post(search_url, json=search_data, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                documents = result.get('results', [])
                print(f"  找到 {len(documents)} 个相关文档")
                
                for i, doc in enumerate(documents):
                    title = doc.get('title', '未知标题')
                    similarity = doc.get('similarity', 0)
                    content_preview = doc.get('content', '')[:100] + "..."
                    print(f"    {i+1}. {title} (相似度: {similarity:.3f})")
                    print(f"       内容预览: {content_preview}")
            else:
                print(f"  ❌ 搜索失败: {response.status_code}")
                
        except Exception as e:
            print(f"  ❌ 搜索异常: {str(e)}")

if __name__ == "__main__":
    doc_id = upload_web_diagnosis_doc()
    
    if doc_id:
        test_search_after_upload(doc_id)
    else:
        print("❌ 文档上传失败，无法进行搜索测试")