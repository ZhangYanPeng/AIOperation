#!/usr/bin/env python3
"""
上传web_site_diagnosis_example.md到知识库
"""
import requests
import os

def upload_web_diagnosis_doc():
    """上传网站诊断文档"""
    file_path = "knowledge_base/troubleshooting/web_site_diagnosis_example.md"
    
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return False
    
    try:
        # 检查当前知识库中的文档
        print("📚 检查当前知识库文档...")
        response = requests.get("http://localhost:8003/api/v1/knowledge/documents")
        if response.status_code == 200:
            result = response.json()
            documents = result.get("data", {}).get("documents", [])
            titles = [doc.get("title", "") for doc in documents]
            print(f"当前文档数量: {len(documents)}")
            
            # 检查是否已存在相同文档
            target_title = "Web网站故障排查知识库"
            if target_title in titles:
                print(f"⚠️ 文档已存在: {target_title}")
                return True
        
        # 尝试上传文档
        print(f"📤 尝试上传文档: {file_path}")
        
        # 首先尝试 /upload 端点
        with open(file_path, 'rb') as f:
            files = {'file': f}
            data = {
                'title': 'Web网站故障排查知识库',
                'category': 'troubleshooting',
                'tags': 'website,troubleshooting,diagnosis,web',
                'document_type': 'markdown'
            }
            
            response = requests.post(
                "http://localhost:8003/api/v1/knowledge/documents/upload",
                files=files,
                data=data,
                timeout=60
            )
            
            print(f"上传响应状态: {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ 文档上传成功!")
                print(f"文档ID: {result.get('data', {}).get('document_id')}")
                return True
            elif response.status_code == 405:
                print("⚠️ 方法不允许，尝试其他端点...")
                
                # 尝试 POST 到基础端点
                with open(file_path, 'rb') as f2:
                    files2 = {'file': f2}
                    response2 = requests.post(
                        "http://localhost:8003/api/v1/knowledge/documents",
                        files=files2,
                        data=data,
                        timeout=60
                    )
                    
                    print(f"备用端点响应状态: {response2.status_code}")
                    print(f"备用端点响应: {response2.text[:200]}")
                    
                    if response2.status_code == 200:
                        print("✅ 通过备用端点上传成功!")
                        return True
            
        print("❌ 文档上传失败")
        return False
        
    except Exception as e:
        print(f"❌ 上传异常: {e}")
        return False

def test_search_after_upload():
    """上传后测试搜索"""
    print("\n🔍 测试搜索功能...")
    search_data = {
        "query": "我无法访问www.baidu.com这个网站",
        "max_results": 5,
        "min_similarity": 0.0
    }
    
    response = requests.post(
        "http://localhost:8003/api/v1/knowledge/documents/search",
        json=search_data,
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        documents = result.get("data", {}).get("documents", [])
        print(f"搜索结果: {len(documents)} 个文档")
        
        for doc in documents:
            if "网站" in doc.get("title", "") or "web" in doc.get("title", "").lower():
                print(f"✅ 找到网站相关文档: {doc.get('title')}")
                print(f"   相似度: {doc.get('similarity_score', 0):.3f}")
                return True
        
        print("⚠️ 搜索结果中没有网站相关文档")
    else:
        print(f"❌ 搜索失败: {response.status_code}")
    
    return False

if __name__ == "__main__":
    print("🚀 上传web_site_diagnosis_example.md到知识库")
    print("=" * 50)
    
    # 上传文档
    if upload_web_diagnosis_doc():
        # 等待处理完成
        print("\n⏳ 等待文档处理...")
        import time
        time.sleep(5)
        
        # 测试搜索
        test_search_after_upload()
    else:
        print("❌ 上传失败，请检查服务状态")