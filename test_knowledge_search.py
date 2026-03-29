#!/usr/bin/env python3
"""
测试知识库搜索功能
"""
import asyncio
import httpx
import json

async def test_knowledge_search():
    """测试知识库搜索"""
    print("🔍 测试知识库搜索功能")
    
    # 测试查询
    test_queries = [
        "我无法访问www.baidu.com这个网站",
        "网站无法访问",
        "DNS解析",
        "网络连通性",
        "web site",
        "网站故障",
        "故障排查"
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for query in test_queries:
            print(f"\n📝 查询: {query}")
            try:
                response = await client.post(
                    "http://localhost:8003/api/v1/knowledge/documents/search",
                    json={
                        "query": query,
                        "max_results": 5,
                        "min_similarity": 0.0
                    }
                )
                
                print(f"状态码: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
                    
                    # 检查是否有结果
                    documents = result.get("data", {}).get("documents") or result.get("results", [])
                    if documents:
                        print(f"✅ 找到 {len(documents)} 个结果")
                        for i, doc in enumerate(documents):
                            print(f"  {i+1}. {doc.get('title', '未知标题')}")
                    else:
                        print("⚠️ 无搜索结果")
                else:
                    print(f"❌ 请求失败: {response.text}")
                    
            except Exception as e:
                print(f"❌ 异常: {e}")

async def test_knowledge_list():
    """测试知识库文档列表"""
    print("\n📚 测试知识库文档列表")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get("http://localhost:8003/api/v1/knowledge/documents")
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
                
                documents = result.get("data", {}).get("documents") or result.get("documents", [])
                print(f"📄 知识库中共有 {len(documents)} 个文档")
                
                for i, doc in enumerate(documents):
                    print(f"  {i+1}. {doc.get('title', '未知标题')} (类别: {doc.get('category', '未知')})")
            else:
                print(f"❌ 请求失败: {response.text}")
                
        except Exception as e:
            print(f"❌ 异常: {e}")

async def test_health():
    """测试健康检查"""
    print("\n🏥 测试健康检查")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get("http://localhost:8003/health")
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"健康状态: {json.dumps(result, ensure_ascii=False, indent=2)}")
            else:
                print(f"❌ 健康检查失败: {response.text}")
                
        except Exception as e:
            print(f"❌ 健康检查异常: {e}")

async def main():
    """主函数"""
    print("="*60)
    print("知识库服务测试工具")
    print("="*60)
    
    await test_health()
    await test_knowledge_list()
    await test_knowledge_search()

if __name__ == "__main__":
    asyncio.run(main())