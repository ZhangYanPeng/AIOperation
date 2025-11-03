"""检查知识库中的API endpoint定义"""
import requests
import json

# 查询知识库文档
response = requests.get(
    'http://localhost:9200/aioperation_documents/_search',
    headers={'Content-Type': 'application/json'},
    json={
        "query": {
            "match": {
                "title": "diagnosis_flow_website"
            }
        },
        "size": 1
    }
)

result = response.json()

if result['hits']['total']['value'] > 0:
    doc = result['hits']['hits'][0]['_source']
    print("=" * 60)
    print("📚 找到知识库文档")
    print("=" * 60)
    print(f"标题: {doc.get('title', 'N/A')}")
    print(f"分类: {doc.get('category', 'N/A')}")
    print("\n" + "=" * 60)
    print("📄 文档内容（前2000字符）:")
    print("=" * 60)
    content = doc.get('content', '')
    print(content[:2000])
    
    # 检查是否包含正确的endpoint
    if '/dns/resolve' in content:
        print("\n✅ 文档中包含正确的endpoint: /dns/resolve")
    else:
        print("\n❌ 文档中未找到 /dns/resolve")
        
    if '/network_management/' in content:
        print("⚠️ 文档中包含错误的路径: /network_management/")
    
else:
    print("❌ 未找到知识库文档")
