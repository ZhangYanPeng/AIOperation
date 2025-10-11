#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查知识库中的所有文档
"""
import requests
import json

def check_all_documents():
    url = "http://localhost:8003/api/v1/knowledge/documents"
    
    try:
        response = requests.get(url, timeout=30)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            documents = data.get('documents', [])
            
            print(f"\n知识库中共有 {len(documents)} 个文档:")
            
            web_diagnosis_found = False
            for i, doc in enumerate(documents, 1):
                title = doc.get('title', 'N/A')
                file_name = doc.get('file_name', 'N/A')
                doc_id = doc.get('id', 'N/A')
                status = doc.get('status', 'N/A')
                
                print(f"\n文档 {i}:")
                print(f"  ID: {doc_id}")
                print(f"  标题: {title}")
                print(f"  文件名: {file_name}")
                print(f"  状态: {status}")
                
                # 检查是否是网站诊断文档
                if ('web_site_diagnosis' in title.lower() or 
                    'web_site_diagnosis' in file_name.lower() or
                    'website' in title.lower() and 'diagnosis' in title.lower() or
                    '网站' in title or '故障' in title):
                    print(f"  ✓ 这可能是网站诊断相关文档!")
                    web_diagnosis_found = True
            
            if not web_diagnosis_found:
                print(f"\n❌ 未找到 web_site_diagnosis_example.md 相关文档!")
                print(f"需要重新上传该文档到知识库。")
            else:
                print(f"\n✓ 找到了网站诊断相关文档")
        
    except Exception as e:
        print(f"请求异常: {str(e)}")

if __name__ == "__main__":
    check_all_documents()