#!/usr/bin/env python3
"""
测试知识库文档上传功能的独立脚本
用于验证后端API是否正常工作
"""

import requests
import json
import os
from pathlib import Path

def test_knowledge_upload():
    """测试知识库文档上传"""
    
    # API配置
    base_url = "http://localhost:8000"
    api_url = f"{base_url}/api/v1"
    
    print("🧪 开始测试知识库文档上传功能...")
    
    # 1. 测试健康检查
    print("\n1️⃣ 测试API健康状态...")
    try:
        health_response = requests.get(f"{api_url}/health", timeout=5)
        print(f"   健康检查状态: {health_response.status_code}")
        if health_response.ok:
            print(f"   健康检查响应: {health_response.json()}")
        else:
            print(f"   健康检查失败: {health_response.text}")
    except Exception as e:
        print(f"   ❌ 健康检查失败: {e}")
        return
    
    # 2. 获取或创建访问令牌
    print("\n2️⃣ 获取访问令牌...")
    try:
        # 尝试注册默认用户
        register_data = {
            "username": "admin",
            "password": "admin123",
            "email": "admin@example.com",
            "full_name": "Administrator"
        }
        register_response = requests.post(f"{api_url}/auth/register", json=register_data)
        if register_response.ok:
            print("   ✅ 默认用户创建成功")
        else:
            print("   ⚠️ 默认用户可能已存在")
        
        # 登录获取token
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        login_response = requests.post(f"{api_url}/auth/login", json=login_data)
        if login_response.ok:
            token = login_response.json()["access_token"]
            print("   ✅ 登录成功，获取到访问令牌")
        else:
            print(f"   ❌ 登录失败: {login_response.text}")
            return
            
    except Exception as e:
        print(f"   ❌ 认证失败: {e}")
        return
    
    # 3. 准备测试文件
    print("\n3️⃣ 准备测试文件...")
    test_file_path = Path("d:/WorkSpace/AIOperation/knowledge_base/interfaces/network_management_api.md")
    
    if not test_file_path.exists():
        print(f"   ❌ 测试文件不存在: {test_file_path}")
        return
    
    print(f"   ✅ 找到测试文件: {test_file_path}")
    print(f"   文件大小: {test_file_path.stat().st_size} 字节")
    
    # 4. 测试文档上传
    print("\n4️⃣ 测试文档上传...")
    try:
        headers = {
            "Authorization": f"Bearer {token}"
        }
        
        with open(test_file_path, "rb") as f:
            files = {"file": (test_file_path.name, f, "text/markdown")}
            data = {
                "category": "interfaces",
                "description": "网管系统接口文档示例"
            }
            
            upload_response = requests.post(
                f"{api_url}/knowledge/documents/upload",
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )
            
            print(f"   上传响应状态码: {upload_response.status_code}")
            print(f"   上传响应内容: {upload_response.text}")
            
            if upload_response.ok:
                result = upload_response.json()
                print("   ✅ 文档上传成功!")
                print(f"   文档ID: {result.get('data', {}).get('document_id', 'N/A')}")
                return result.get('data', {}).get('document_id')
            else:
                print(f"   ❌ 文档上传失败")
                return None
                
    except Exception as e:
        print(f"   ❌ 上传过程出错: {e}")
        return None
    
    # 5. 测试文档列表获取
    print("\n5️⃣ 测试文档列表获取...")
    try:
        list_response = requests.get(
            f"{api_url}/knowledge/documents",
            headers=headers,
            timeout=10
        )
        
        print(f"   列表响应状态码: {list_response.status_code}")
        if list_response.ok:
            documents = list_response.json()
            print(f"   ✅ 成功获取文档列表，共 {len(documents.get('data', {}).get('documents', []))} 个文档")
        else:
            print(f"   ❌ 获取文档列表失败: {list_response.text}")
            
    except Exception as e:
        print(f"   ❌ 获取文档列表出错: {e}")


if __name__ == "__main__":
    test_knowledge_upload()