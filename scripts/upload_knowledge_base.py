#!/usr/bin/env python3
"""
知识库文档上传工具
将创建的知识库文档上传到向量数据库
"""

import os
import sys
import requests
from pathlib import Path

# 配置
API_BASE = "http://localhost:8000"  # 使用8000端口
KNOWLEDGE_BASE_DIR = Path("../knowledge_base")  # 相对路径

# 文档列表
DOCUMENTS = [
    {
        "file": KNOWLEDGE_BASE_DIR / "classification/problem_type_classification.md",
        "title": "问题类型自动分类规则",
        "category": "classification_knowledge",
        "tags": ["分类", "问题类型", "自动识别", "诊断类型"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "troubleshooting/web_site_diagnosis_example.md",
        "title": "Web网站故障排查知识库",
        "category": "diagnosis_knowledge",
        "tags": ["网站", "故障排查", "诊断", "web", "自动化流程"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "parsing/api_parsing_dns.md",
        "title": "DNS解析结果解析指导",
        "category": "execution_knowledge",
        "tags": ["dns", "parsing", "api", "解析规则"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "parsing/api_parsing_ping.md",
        "title": "Ping测试结果解析指导",
        "category": "execution_knowledge",
        "tags": ["ping", "parsing", "api", "连通性测试"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "parsing/api_parsing_http.md",
        "title": "HTTP服务检查结果解析指导",
        "category": "execution_knowledge",
        "tags": ["http", "parsing", "api", "服务检查"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "flows/diagnosis_flow_website.md",
        "title": "网站访问故障诊断流程",
        "category": "diagnosis_knowledge",
        "tags": ["website", "diagnosis", "flow", "诊断流程"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "mappings/parameter_mapping_network.md",
        "title": "网络诊断参数映射规则",
        "category": "analysis_knowledge",
        "tags": ["network", "mapping", "parameters", "参数映射"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "context/context_management_network.md",
        "title": "网络诊断上下文管理",
        "category": "knowledge_management",
        "tags": ["network", "context", "management", "上下文管理"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "errors/error_handling_network.md",
        "title": "网络诊断错误处理策略",
        "category": "knowledge_management",
        "tags": ["network", "error", "handling", "错误处理"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "troubleshooting/lan_network_troubleshooting.md",
        "title": "局域网网络故障诊断指南",
        "category": "diagnosis_knowledge",
        "tags": ["局域网", "网络故障", "诊断", "troubleshooting"]
    },
    {
        "file": KNOWLEDGE_BASE_DIR / "interfaces/network_management_api.md",
        "title": "网络管理API接口文档",
        "category": "execution_knowledge",
        "tags": ["API", "网络管理", "接口文档", "执行"]
    }
]


def check_service():
    """检查知识库服务是否运行"""
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code == 200:
            print("✅ 知识库服务运行正常")
            return True
    except requests.RequestException as e:
        print(f"❌ 无法连接到知识库服务: {e}")
        print(f"   请确保服务运行在 {API_BASE}")
        return False
    
    return False


def upload_document(doc_info):
    """上传单个文档"""
    file_path = doc_info["file"]
    
    print(f"\n上传: {file_path.name}")
    print(f"  标题: {doc_info['title']}")
    print(f"  分类: {doc_info['category']}")
    
    if not file_path.exists():
        print(f"  ❌ 文件不存在: {file_path}")
        return False
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': (file_path.name, f, 'text/markdown')}
            data = {
                'title': doc_info['title'],
                'category': doc_info['category'],
                'tags': ','.join(doc_info['tags']),
                'document_type': 'markdown'
            }
            
            response = requests.post(
                f"{API_BASE}/api/v1/knowledge/documents",
                files=files,
                data=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success') or result.get('code') == 200:
                    print("  ✅ 上传成功")
                    doc_id = result.get('data', {}).get('id') or result.get('document_id')
                    if doc_id:
                        print(f"  文档ID: {doc_id}")
                    return True
                else:
                    print(f"  ❌ 上传失败: {result.get('message', '未知错误')}")
                    return False
            else:
                print(f"  ❌ HTTP错误: {response.status_code}")
                print(f"  响应: {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"  ❌ 异常: {e}")
        return False


def main():
    """主函数"""
    print("=" * 50)
    print("知识库文档上传工具")
    print("=" * 50)
    print()
    
    # 检查服务
    print("1. 检查服务状态...")
    if not check_service():
        print("\n提示: 请先启动知识库服务")
        print("命令: python3 enhanced_api_server_v2.py")
        sys.exit(1)
    
    # 上传文档
    print(f"\n2. 开始上传 {len(DOCUMENTS)} 个文档...")
    
    success_count = 0
    fail_count = 0
    
    for doc_info in DOCUMENTS:
        if upload_document(doc_info):
            success_count += 1
        else:
            fail_count += 1
    
    # 总结
    print("\n" + "=" * 50)
    print("上传完成")
    print("=" * 50)
    print(f"成功: {success_count} 个")
    print(f"失败: {fail_count} 个")
    print()
    
    if fail_count == 0:
        print("✅ 所有文档上传成功!")
        return 0
    else:
        print("⚠️  部分文档上传失败,请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
