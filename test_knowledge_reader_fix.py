#!/usr/bin/env python3
"""
测试修复后的知识库文档读取功能
"""
import asyncio
import sys
import os

# 添加路径以导入后端模块
sys.path.append('backend')

from backend.agents.knowledge_reader import get_knowledge_reader

async def test_knowledge_reader():
    """测试知识文档读取器"""
    print("🧪 正在测试修复后的知识文档读取器...")
    
    try:
        # 获取知识文档读取器
        reader = get_knowledge_reader()
        
        # 测试读取web_site_diagnosis_example.md
        document_name = "web_site_diagnosis_example.md"
        print(f"\n🔍 正在读取文档: {document_name}")
        
        content = await reader.read_document(document_name)
        
        if content:
            print(f"✅ 成功读取文档!")
            print(f"📄 内容长度: {len(content)} 字符")
            print(f"📄 内容预览:")
            print("-" * 50)
            print(content[:500])  # 显示前500个字符
            print("-" * 50)
        else:
            print("❌ 文档读取失败，返回None")
        
        return content is not None
        
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_knowledge_reader())
    if success:
        print("\n🎉 测试成功! 知识文档读取器修复完成!")
    else:
        print("\n💥 测试失败! 需要进一步调试...")