#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查搜索响应数据结构
"""
import requests
import json

def analyze_search_response():
    url = "http://localhost:8003/api/v1/knowledge/documents/search"
    
    payload = {
        "query": "我无法访问www.baidu.com这个网站",
        "max_results": 5,
        "min_similarity": 0.0
    }
    
    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n原始响应数据结构:")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            
            # 分析数据结构
            print(f"\n数据结构分析:")
            print(f"顶级键: {list(data.keys())}")
            
            if 'data' in data:
                data_section = data['data']
                print(f"data段键: {list(data_section.keys())}")
                
                if 'results' in data_section:
                    results = data_section['results']
                    print(f"results段有 {len(results)} 个结果")
                    
                    if results:
                        print(f"第一个结果的键: {list(results[0].keys())}")
                        print(f"第一个结果标题: {results[0].get('title', 'N/A')}")
                        print(f"第一个结果相似度: {results[0].get('similarity_score', 0)}")
                        
                        # 检查是否包含网站诊断文档
                        for i, result in enumerate(results):
                            title = result.get('title', '')
                            file_name = result.get('file_name', '')
                            similarity = result.get('similarity_score', 0)
                            
                            print(f"\n结果 {i+1}:")
                            print(f"  标题: {title}")
                            print(f"  文件名: {file_name}")
                            print(f"  相似度: {similarity:.4f}")
                            
                            if 'web_site_diagnosis' in title.lower() or 'web_site_diagnosis' in file_name.lower():
                                print(f"  ✓ 找到网站诊断文档!")
        
    except Exception as e:
        print(f"请求异常: {str(e)}")

if __name__ == "__main__":
    analyze_search_response()