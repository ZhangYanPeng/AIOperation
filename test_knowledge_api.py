#!/usr/bin/env python3
"""
测试知识库API所有功能
"""

import requests
import json

def test_knowledge_apis():
    """测试知识库所有API端点"""
    base_url = "http://localhost:8003/api/v1/knowledge"
    
    print("🧪 开始测试知识库API功能...")
    
    try:
        # 1. 获取文档列表
        print("\n📋 测试获取文档列表...")
        response = requests.get(f"{base_url}/documents")
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            documents = data['data']['documents']
            print(f"✅ 找到 {len(documents)} 个文档")
            
            if documents:
                doc_id = documents[0]['id']
                filename = documents[0]['file_name']
                print(f"📄 将使用文档: {filename} (ID: {doc_id})")
                
                # 2. 测试文档详情
                print(f"\n📖 测试获取文档详情...")
                detail_response = requests.get(f"{base_url}/documents/{doc_id}")
                print(f"状态码: {detail_response.status_code}")
                if detail_response.status_code == 200:
                    print("✅ 文档详情获取成功")
                
                # 3. 测试下载文档
                print(f"\n⬇️ 测试下载文档...")
                download_response = requests.get(f"{base_url}/documents/{doc_id}/download")
                print(f"状态码: {download_response.status_code}")
                if download_response.status_code == 200:
                    content_length = len(download_response.content)
                    print(f"✅ 文档下载成功，大小: {content_length} 字节")
                    
                    # 检查文件头
                    content_type = download_response.headers.get('content-type', '')
                    disposition = download_response.headers.get('content-disposition', '')
                    print(f"   Content-Type: {content_type}")
                    print(f"   Content-Disposition: {disposition}")
                else:
                    print(f"❌ 文档下载失败: {download_response.text}")
                
                # 4. 测试文档预览
                print(f"\n👁️ 测试文档预览...")
                preview_response = requests.get(f"{base_url}/documents/{doc_id}/preview")
                print(f"状态码: {preview_response.status_code}")
                if preview_response.status_code == 200:
                    preview_data = preview_response.json()
                    content = preview_data['data']['content']
                    print(f"✅ 文档预览成功，内容长度: {len(content)} 字符")
                    print(f"   预览内容: {content[:100]}...")
                
            else:
                print("⚠️ 没有找到文档，跳过文档相关测试")
        
        # 5. 测试获取分类
        print(f"\n🏷️ 测试获取分类列表...")
        categories_response = requests.get(f"{base_url}/categories")
        print(f"状态码: {categories_response.status_code}")
        if categories_response.status_code == 200:
            categories_data = categories_response.json()
            categories = categories_data['data']['categories']
            print(f"✅ 找到 {len(categories)} 个分类: {categories}")
        
        # 6. 测试获取标签
        print(f"\n🔖 测试获取标签列表...")
        tags_response = requests.get(f"{base_url}/tags")
        print(f"状态码: {tags_response.status_code}")
        if tags_response.status_code == 200:
            tags_data = tags_response.json()
            tags = tags_data['data']['tags']
            print(f"✅ 找到 {len(tags)} 个标签: {tags}")
        
        # 7. 测试搜索文档
        print(f"\n🔍 测试搜索文档...")
        search_response = requests.post(f"{base_url}/documents/search", json={
            "query": "network",
            "category": None,
            "tags": []
        })
        print(f"状态码: {search_response.status_code}")
        if search_response.status_code == 200:
            search_data = search_response.json()
            found_docs = search_data['data']['documents']
            print(f"✅ 搜索到 {len(found_docs)} 个文档")
        
        # 8. 测试统计信息
        print(f"\n📊 测试统计信息...")
        stats_response = requests.get(f"{base_url}/stats")
        print(f"状态码: {stats_response.status_code}")
        if stats_response.status_code == 200:
            stats_data = stats_response.json()
            stats = stats_data['data']
            print(f"✅ 统计信息获取成功:")
            print(f"   总文档数: {stats['total_documents']}")
            print(f"   已完成: {stats['completed_documents']}")
            print(f"   处理中: {stats['processing_documents']}")
            print(f"   失败: {stats['failed_documents']}")
        
        print(f"\n🎉 所有API测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    test_knowledge_apis()