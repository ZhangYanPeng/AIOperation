#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用文件上传方式重新上传网站诊断文档到知识库
"""
import requests
import os
import time

def upload_web_diagnosis_file():
    """通过文件上传方式上传网站诊断文档"""
    upload_url = "http://localhost:8003/api/v1/knowledge/documents"
    
    # 文件路径
    file_path = r"d:\WorkSpace\AIOperation\knowledge_base\troubleshooting\web_site_diagnosis_example.md"
    
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return None
    
    print(f"📤 开始上传网站诊断文档...")
    print(f"文件路径: {file_path}")
    print(f"文件大小: {os.path.getsize(file_path)} 字节")
    
    try:
        # 准备文件和数据
        with open(file_path, 'rb') as f:
            files = {
                'file': ('web_site_diagnosis_example.md', f, 'text/markdown')
            }
            
            data = {
                'title': 'Web网站故障排查知识库',
                'category': 'troubleshooting',
                'tags': '网站故障,诊断,排查,网站访问,DNS,网络连通性',
                'document_type': 'markdown',
                'description': '网站访问故障的完整诊断和排查指南'
            }
            
            # 发送上传请求
            response = requests.post(
                upload_url,
                files=files,
                data=data,
                timeout=120
            )
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            
            # 检查不同格式的响应
            success = result.get('success') or result.get('code') == 200
            
            if success:
                # 提取文档ID
                data_section = result.get('data', {})
                doc_id = (data_section.get('id') or 
                         data_section.get('document_id') or 
                         result.get('document_id'))
                
                print(f"✅ 文档上传成功!")
                print(f"文档ID: {doc_id}")
                print(f"状态: 文档正在进行AI分析和向量化处理...")
                
                return doc_id
            else:
                print(f"❌ 上传失败: {result.get('message', '未知错误')}")
        else:
            print(f"❌ 上传请求失败: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ 上传异常: {str(e)}")
    
    return None

def wait_for_processing(doc_id, max_wait_time=120):
    """等待文档处理完成"""
    print(f"\n⏳ 等待文档处理完成 (最多等待 {max_wait_time} 秒)...")
    
    # 检查文档状态的URL
    status_url = f"http://localhost:8003/api/v1/knowledge/documents/{doc_id}"
    
    start_time = time.time()
    check_interval = 10  # 每10秒检查一次
    
    while time.time() - start_time < max_wait_time:
        try:
            response = requests.get(status_url, timeout=30)
            if response.status_code == 200:
                result = response.json()
                data = result.get('data', {})
                status = data.get('status', 'unknown')
                
                print(f"文档状态: {status}")
                
                if status == 'completed':
                    print(f"✅ 文档处理完成!")
                    return True
                elif status in ['failed', 'error']:
                    print(f"❌ 文档处理失败: {data.get('error', '未知错误')}")
                    return False
                    
        except Exception as e:
            print(f"检查状态异常: {str(e)}")
        
        print(f"⏳ 继续等待... (已等待 {int(time.time() - start_time)} 秒)")
        time.sleep(check_interval)
    
    print(f"⚠️ 等待超时，但处理可能仍在继续...")
    return False

def test_search_functionality():
    """测试搜索功能"""
    search_url = "http://localhost:8003/api/v1/knowledge/documents/search"
    
    test_queries = [
        "我无法访问www.baidu.com这个网站",
        "网站打不开怎么办",
        "DNS解析失败",
        "网站故障排查",
        "百度网站访问不了"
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
                
                # 处理不同的响应格式
                results = []
                if 'data' in search_data:
                    results = search_data['data'].get('results', [])
                elif 'results' in search_data:
                    results = search_data['results']
                
                print(f"  搜索结果数量: {len(results)}")
                
                if results:
                    # 检查是否找到网站诊断文档
                    found_target = False
                    for i, result in enumerate(results):
                        title = result.get('title', '')
                        similarity = result.get('similarity_score', result.get('similarity', 0))
                        
                        print(f"    结果 {i+1}: {title} (相似度: {similarity:.4f})")
                        
                        if ('网站故障排查' in title or 
                            'Web网站故障' in title or
                            'web_site_diagnosis' in result.get('file_name', '')):
                            found_target = True
                            print(f"    ✅ 找到目标文档!")
                    
                    if not found_target:
                        print(f"    ⚠️ 未找到目标文档")
                else:
                    print(f"    ❌ 无搜索结果")
                    
            else:
                print(f"    ❌ 搜索失败: HTTP {search_response.status_code}")
                print(f"    响应: {search_response.text[:100]}")
                
        except Exception as e:
            print(f"    ❌ 搜索异常: {str(e)}")

if __name__ == "__main__":
    # 1. 上传文档
    doc_id = upload_web_diagnosis_file()
    
    if doc_id:
        # 2. 等待处理完成
        processing_complete = wait_for_processing(doc_id, max_wait_time=90)
        
        # 3. 测试搜索 (不管处理是否完成都测试一下)
        test_search_functionality()
        
        if processing_complete:
            print(f"\n🎉 文档上传和处理完成! 现在应该可以正常检索了.")
        else:
            print(f"\n⚠️ 文档可能还在处理中，请稍后再试搜索功能.")
    else:
        print(f"\n❌ 文档上传失败，请检查知识库服务状态.")