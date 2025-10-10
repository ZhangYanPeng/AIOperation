#!/usr/bin/env python3
"""
测试知识库文档上传API
"""

import requests
import os

def test_upload_api():
    """测试文档上传API"""
    
    # 创建一个测试的markdown文件
    test_content = """# 测试文档

这是一个测试用的markdown文档。

## 测试内容

- 测试项目1
- 测试项目2
- 测试项目3

## 代码示例

```python
def hello_world():
    print("Hello, World!")
```

这个文档用于测试知识库上传功能。
"""
    
    # 保存为临时文件
    test_file_path = "test_document.md"
    with open(test_file_path, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print("📤 测试知识库文档上传API...")
    
    try:
        # 准备上传数据
        files = {
            'file': ('test_document.md', open(test_file_path, 'rb'), 'text/markdown')
        }
        
        data = {
            'category': 'general',
            'document_type': 'markdown',
            'tags': 'test,upload',
            'title': '测试文档'
        }
        
        # 发送请求
        url = "http://localhost:8000/api/v1/knowledge/documents"
        print(f"请求URL: {url}")
        
        response = requests.post(url, files=files, data=data)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            print("✅ 文档上传测试成功！")
        else:
            print(f"❌ 文档上传测试失败: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")
    
    finally:
        # 清理测试文件
        if os.path.exists(test_file_path):
            os.remove(test_file_path)
            print(f"🗑️ 已删除测试文件: {test_file_path}")

if __name__ == "__main__":
    test_upload_api()