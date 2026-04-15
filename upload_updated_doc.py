#!/usr/bin/env python3
"""
上传更新后的LAN网络故障排查文档
"""

import requests
import os

def upload_updated_document():
    """上传更新后的文档到知识库"""
    
    # 文件路径
    file_path = r"d:\WorkSpace\AIOperation\knowledge_base\troubleshooting\lan_network_troubleshooting.md"
    
    # 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return
    
    # 准备上传数据
    upload_url = "http://localhost:8003/api/v1/knowledge/documents"
    
    with open(file_path, 'r', encoding='utf-8') as f:
        file_content = f.read()
    
    # 创建multipart form data
    files = {
        'file': ('lan_network_troubleshooting_v2.md', file_content, 'text/markdown')
    }
    
    data = {
        'category': 'troubleshooting',
        'document_type': 'markdown',
        'tags': 'lan,network,troubleshooting,automation,api',
        'title': 'LAN网络故障排查知识库 v2.0 (支持API自动化)'
    }
    
    try:
        print("📤 开始上传更新后的文档...")
        response = requests.post(upload_url, files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ 文档上传成功!")
            print(f"   文档ID: {result['data']['document_id']}")
            print(f"   文件名: {result['data']['filename']}")
            print(f"   状态: {result['data']['status']}")
            print(f"   预计处理时间: {result['data'].get('estimated_processing_time', '未知')}")
            
            # 检查处理状态
            doc_id = result['data']['document_id']
            print("\n⏳ 等待AI处理完成...")
            
            import time
            for i in range(12):  # 最多等待60秒
                time.sleep(5)
                status_response = requests.get(f"http://localhost:8003/api/v1/knowledge/documents/{doc_id}")
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    doc_status = status_data['data']['status']
                    print(f"   处理状态: {doc_status}")
                    
                    if doc_status == 'completed':
                        print("✅ 文档AI处理完成!")
                        break
                    elif doc_status == 'failed':
                        print("❌ 文档AI处理失败!")
                        break
                else:
                    print(f"⚠️ 无法获取处理状态: {status_response.status_code}")
            
        else:
            print(f"❌ 上传失败: {response.status_code}")
            print(f"   错误信息: {response.text}")
            
    except Exception as e:
        print(f"❌ 上传过程中出错: {e}")

if __name__ == "__main__":
    upload_updated_document()