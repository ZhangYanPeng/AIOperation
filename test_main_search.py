#!/usr/bin/env python3
"""
测试主服务器的知识库检索功能
"""
import asyncio
import httpx
import json

async def test_main_server_search():
    """测试主服务器的知识库检索"""
    print("🔍 测试主服务器知识库检索功能")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # 直接调用主服务器中的搜索函数
            response = await client.post(
                "http://localhost:8003/api/v1/knowledge/documents/search",
                json={
                    "query": "我无法访问www.baidu.com这个网站",
                    "max_results": 5,
                    "min_similarity": 0.0
                }
            )
            
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                search_result = response.json()
                print(f"完整响应: {json.dumps(search_result, ensure_ascii=False, indent=2)}")
                
                # 检查是否符合主服务器期望的格式
                success = search_result.get("success") or search_result.get("code") == 200
                data = search_result.get("data", {})
                documents = data.get("documents") or data.get("results", [])
                
                print(f"\n主服务器解析结果:")
                print(f"- success 标识: {success}")
                print(f"- 文档数量: {len(documents)}")
                
                if documents:
                    print(f"- 相关文档:")
                    for i, doc in enumerate(documents):
                        print(f"  {i+1}. {doc.get('title', '未知')}")
                        if "网站" in doc.get('title', '') or "web" in doc.get('title', '').lower():
                            print(f"     ✅ 找到网站相关文档!")
                
                return documents
            else:
                print(f"❌ 请求失败: {response.text}")
                return []
                
        except Exception as e:
            print(f"❌ 异常: {e}")
            return []

async def main():
    await test_main_server_search()

if __name__ == "__main__":
    asyncio.run(main())