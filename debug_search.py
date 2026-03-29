#!/usr/bin/env python3
"""
调试知识库搜索响应格式
"""
import requests
import json

def debug_search_response():
    """调试搜索响应格式"""
    print("🔍 调试知识库搜索响应格式")
    
    # 测试用例
    queries = [
        "我无法访问www.baidu.com这个网站",
        "网站无法访问", 
        "web site diagnosis",
        "故障排查"
    ]
    
    for query in queries:
        print(f"\n🔎 查询: '{query}'")
        search_data = {
            "query": query,
            "max_results": 5,
            "min_similarity": 0.0
        }
        
        try:
            response = requests.post(
                "http://localhost:8003/api/v1/knowledge/documents/search",
                json=search_data,
                timeout=10
            )
            
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"完整响应结构:")
                print(json.dumps(result, ensure_ascii=False, indent=2))
                
                # 检查各种可能的结果路径
                data = result.get("data", {})
                documents = data.get("documents") or data.get("results", [])
                
                print(f"\n解析结果:")
                print(f"- result.get('success'): {result.get('success')}")
                print(f"- result.get('code'): {result.get('code')}")
                print(f"- data.get('documents'): {len(data.get('documents', []))} 个")
                print(f"- data.get('results'): {len(data.get('results', []))} 个")
                print(f"- 最终文档数量: {len(documents)}")
                
                if documents:
                    print(f"\n前3个文档:")
                    for i, doc in enumerate(documents[:3]):
                        print(f"  {i+1}. 标题: {doc.get('title', '未知')}")
                        print(f"     ID: {doc.get('id', '未知')}")
                        print(f"     类别: {doc.get('category', '未知')}")
                        print(f"     内容预览: {doc.get('content_preview', doc.get('content', ''))[:50]}...")
                else:
                    print("⚠️ 无搜索结果")
                    
                print("-" * 50)
            else:
                print(f"❌ 请求失败: {response.text}")
                
        except Exception as e:
            print(f"❌ 异常: {e}")

if __name__ == "__main__":
    debug_search_response()