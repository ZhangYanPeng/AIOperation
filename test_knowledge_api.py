"""
测试知识库API
"""
import requests
import json

def test_knowledge_api():
    base_url = "http://localhost:8001/api/v1/knowledge"
    
    try:
        # 测试获取文档列表
        print("🔍 测试获取文档列表...")
        response = requests.get(f"{base_url}/documents")
        
        if response.status_code == 200:
            data = response.json()
            documents = data.get('data', {}).get('documents', [])
            
            print(f"✅ 成功获取到 {len(documents)} 个文档:")
            
            for i, doc in enumerate(documents[:5]):  # 只显示前5个
                print(f"  {i+1}. {doc.get('title', 'N/A')}")
                print(f"     分类: {doc.get('category', 'N/A')}")
                print(f"     文件: {doc.get('file_name', 'N/A')}")
                print(f"     大小: {doc.get('file_size', 0)} bytes")
                print()
            
            return True
        else:
            print(f"❌ API请求失败: {response.status_code}")
            print(f"响应内容: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

if __name__ == "__main__":
    print("🚀 开始测试知识库API...")
    if test_knowledge_api():
        print("✅ 测试成功！前端现在可以显示真实的知识库数据。")
    else:
        print("❌ 测试失败！")