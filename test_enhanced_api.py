#!/usr/bin/env python3
"""
测试增强版知识库API
"""

import requests
import os

def test_enhanced_knowledge_api():
    """测试增强版知识库API"""
    
    # 创建测试markdown文件
    test_content = """# 测试增强版知识库

这是一个测试用于增强版知识库的markdown文档。

## AI处理测试

本文档将被AI分析并向量化：

### 1. 内容分析
- 自动提取关键信息
- 智能分块处理
- 生成向量嵌入

### 2. 知识抽取
- 识别重要概念
- 建立知识关联
- 优化检索效果

### 3. 代码示例

```python
def hello_ai():
    print("Hello, Enhanced Knowledge Base!")
    return "AI处理完成"
```

### 4. 运维相关信息

这个文档包含运维知识，应该被正确分类和索引。

## 总结

测试增强版知识库的AI处理能力。
"""
    
    # 保存为临时文件
    test_file_path = "test_enhanced_doc.md"
    with open(test_file_path, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print("🧪 测试增强版知识库API...")
    
    try:
        # 1. 测试健康检查
        print("\n1️⃣ 测试健康检查...")
        health_response = requests.get("http://localhost:8003/health")
        print(f"   健康检查状态: {health_response.status_code}")
        if health_response.status_code == 200:
            health_data = health_response.json()
            print(f"   服务状态: {health_data.get('status')}")
            print(f"   文档数量: {health_data.get('documents_count', 0)}")
        
        # 2. 测试文档上传
        print("\n2️⃣ 测试文档上传...")
        files = {
            'file': ('test_enhanced_doc.md', open(test_file_path, 'rb'), 'text/markdown')
        }
        
        data = {
            'category': 'testing',
            'document_type': 'markdown',
            'tags': 'test,enhanced,ai',
            'title': '增强版知识库测试文档'
        }
        
        upload_response = requests.post(
            "http://localhost:8003/api/v1/knowledge/documents", 
            files=files, 
            data=data
        )
        
        print(f"   上传状态码: {upload_response.status_code}")
        if upload_response.status_code == 200:
            upload_data = upload_response.json()
            print(f"   上传结果: {upload_data.get('message')}")
            document_id = upload_data.get('data', {}).get('document_id')
            print(f"   文档ID: {document_id}")
            
            # 3. 等待AI处理
            print("\n3️⃣ 等待AI处理...")
            import time
            
            for i in range(6):  # 等待最多30秒
                time.sleep(5)
                try:
                    doc_response = requests.get(f"http://localhost:8003/api/v1/knowledge/documents/{document_id}")
                    if doc_response.status_code == 200:
                        doc_data = doc_response.json()
                        status = doc_data.get('data', {}).get('status', 'unknown')
                        print(f"   处理状态: {status}")
                        
                        if status == 'completed':
                            processing_info = doc_data.get('data', {}).get('processing_info', {})
                            print(f"   ✅ AI处理完成!")
                            print(f"   分块数量: {processing_info.get('chunks_created', 0)}")
                            print(f"   嵌入模型: {processing_info.get('embedding_model', 'N/A')}")
                            print(f"   AI分析: {processing_info.get('ai_analysis', 'N/A')}")
                            break
                        elif status == 'failed':
                            print(f"   ❌ AI处理失败")
                            break
                except Exception as e:
                    print(f"   检查状态时出错: {e}")
            
            # 4. 测试文档列表
            print("\n4️⃣ 测试文档列表...")
            list_response = requests.get("http://localhost:8003/api/v1/knowledge/documents")
            if list_response.status_code == 200:
                list_data = list_response.json()
                documents = list_data.get('data', {}).get('documents', [])
                print(f"   文档总数: {len(documents)}")
                for doc in documents:
                    print(f"   - {doc.get('title', 'N/A')} ({doc.get('status', 'N/A')})")
        
        else:
            print(f"   ❌ 上传失败: {upload_response.text}")
            
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")
    
    finally:
        # 清理测试文件
        if os.path.exists(test_file_path):
            os.remove(test_file_path)
            print(f"\n🗑️ 已删除测试文件: {test_file_path}")

if __name__ == "__main__":
    test_enhanced_knowledge_api()