"""
知识库分类限制测试用例
验证智能体分类映射和访问限制的正确性
"""
import pytest
import asyncio
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database.knowledge import AgentType, KnowledgeCategory, ChunkType
from app.services.knowledge.agent_category_service import AgentCategoryService
from app.services.knowledge.enhanced_chunking import DocumentChunker, ChunkingStrategy
from app.api.v1.agent_knowledge_search import CategoryRestrictedVectorService


class TestAgentCategoryService:
    """智能体分类服务测试"""
    
    def setup_method(self):
        """测试设置"""
        self.service = AgentCategoryService()
    
    @pytest.mark.asyncio
    async def test_get_allowed_categories_diagnosis_agent(self):
        """测试诊断智能体的允许分类"""
        categories = await self.service.get_allowed_categories(AgentType.DIAGNOSIS)
        
        assert KnowledgeCategory.DIAGNOSIS_KNOWLEDGE in categories
        assert KnowledgeCategory.EXECUTION_KNOWLEDGE not in categories
        assert KnowledgeCategory.KNOWLEDGE_MANAGEMENT not in categories
        assert KnowledgeCategory.ANALYSIS_KNOWLEDGE not in categories
    
    @pytest.mark.asyncio
    async def test_get_allowed_categories_execution_agent(self):
        """测试执行智能体的允许分类"""
        categories = await self.service.get_allowed_categories(AgentType.EXECUTION)
        
        assert KnowledgeCategory.EXECUTION_KNOWLEDGE in categories
        assert KnowledgeCategory.DIAGNOSIS_KNOWLEDGE not in categories
        assert KnowledgeCategory.KNOWLEDGE_MANAGEMENT not in categories
        assert KnowledgeCategory.ANALYSIS_KNOWLEDGE not in categories
    
    @pytest.mark.asyncio
    async def test_get_allowed_categories_knowledge_agent(self):
        """测试知识智能体的允许分类"""
        categories = await self.service.get_allowed_categories(AgentType.KNOWLEDGE)
        
        assert KnowledgeCategory.KNOWLEDGE_MANAGEMENT in categories
        assert KnowledgeCategory.DIAGNOSIS_KNOWLEDGE not in categories
        assert KnowledgeCategory.EXECUTION_KNOWLEDGE not in categories
        assert KnowledgeCategory.ANALYSIS_KNOWLEDGE not in categories
    
    @pytest.mark.asyncio
    async def test_get_allowed_categories_analysis_agent(self):
        """测试分析智能体的允许分类"""
        categories = await self.service.get_allowed_categories(AgentType.ANALYSIS)
        
        assert KnowledgeCategory.ANALYSIS_KNOWLEDGE in categories
        assert KnowledgeCategory.DIAGNOSIS_KNOWLEDGE not in categories
        assert KnowledgeCategory.EXECUTION_KNOWLEDGE not in categories
        assert KnowledgeCategory.KNOWLEDGE_MANAGEMENT not in categories
    
    @pytest.mark.asyncio
    async def test_validate_search_request_valid(self):
        """测试有效的搜索请求验证"""
        result = await self.service.validate_search_request(
            agent_type=AgentType.DIAGNOSIS,
            query="网站故障排查",
            category_filter=["diagnosis_knowledge"]
        )
        
        assert result["valid"] is True
        assert len(result["errors"]) == 0
        assert "diagnosis_knowledge" in result["filtered_categories"]
    
    @pytest.mark.asyncio
    async def test_validate_search_request_invalid_category(self):
        """测试无效分类的搜索请求验证"""
        result = await self.service.validate_search_request(
            agent_type=AgentType.DIAGNOSIS,
            query="API调用",
            category_filter=["execution_knowledge"]  # 诊断智能体不能访问执行知识库
        )
        
        assert result["valid"] is False
        assert len(result["errors"]) > 0
        assert "not allowed to access" in result["errors"][0]
    
    @pytest.mark.asyncio
    async def test_get_search_restrictions(self):
        """测试获取搜索限制"""
        restrictions = await self.service.get_search_restrictions(AgentType.DIAGNOSIS)
        
        assert "chunk_types" in restrictions
        assert "max_results" in restrictions
        assert "min_score" in restrictions
        assert "symptom_description" in restrictions["chunk_types"]
        assert "troubleshooting_step" in restrictions["chunk_types"]


class TestDocumentChunker:
    """文档分块器测试"""
    
    def setup_method(self):
        """测试设置"""
        self.chunker = DocumentChunker()
    
    def test_select_chunking_strategy_diagnosis_content(self):
        """测试诊断内容的分块策略选择"""
        filename = "web_site_diagnosis_example.md"
        content = """
        # 网站故障诊断
        ## 故障现象
        用户无法访问网站
        ## 排查步骤
        1. 检查网络连接
        2. 验证DNS解析
        """
        
        strategy = self.chunker.select_chunking_strategy(
            filename, content, KnowledgeCategory.DIAGNOSIS_KNOWLEDGE, AgentType.DIAGNOSIS
        )
        
        assert strategy == ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING
    
    def test_select_chunking_strategy_api_content(self):
        """测试API内容的分块策略选择"""
        filename = "network_management_api.md"
        content = """
        # 网络管理API
        ## GET /api/v1/devices
        获取设备列表
        ## POST /api/v1/devices
        创建新设备
        """
        
        strategy = self.chunker.select_chunking_strategy(
            filename, content, KnowledgeCategory.EXECUTION_KNOWLEDGE, AgentType.EXECUTION
        )
        
        assert strategy == ChunkingStrategy.ENDPOINT_BASED_CHUNKING
    
    def test_chunk_troubleshooting_document(self):
        """测试故障排查文档分块"""
        content = """
        # 网络故障排查
        
        ## 故障现象
        网络连接中断，用户无法上网
        
        ## 排查步骤
        
        步骤1：检查物理连接
        确认网线连接是否正常
        
        步骤2：验证IP配置
        检查IP地址和网关设置
        
        ## 解决方案
        重新配置网络参数
        """
        
        chunks = self.chunker.chunk_document(
            content=content,
            filename="network_troubleshooting.md",
            category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
            agent_type=AgentType.DIAGNOSIS
        )
        
        # 验证分块结果
        assert len(chunks) > 0
        
        # 检查是否有故障现象分块
        symptom_chunks = [c for c in chunks if c.metadata.chunk_type == ChunkType.SYMPTOM_DESCRIPTION]
        assert len(symptom_chunks) > 0
        
        # 检查是否有排查步骤分块
        step_chunks = [c for c in chunks if c.metadata.chunk_type == ChunkType.TROUBLESHOOTING_STEP]
        assert len(step_chunks) > 0
        
        # 检查是否有解决方案分块
        solution_chunks = [c for c in chunks if c.metadata.chunk_type == ChunkType.SOLUTION]
        assert len(solution_chunks) > 0
    
    def test_chunk_api_document(self):
        """测试API文档分块"""
        content = """
        # 设备管理API
        
        GET /api/v1/devices
        获取所有设备列表
        参数：
        - page: 页码
        - size: 每页大小
        
        POST /api/v1/devices
        创建新设备
        请求体：
        {
          "name": "设备名称",
          "type": "设备类型"
        }
        """
        
        chunks = self.chunker.chunk_document(
            content=content,
            filename="device_api.md",
            category=KnowledgeCategory.EXECUTION_KNOWLEDGE,
            agent_type=AgentType.EXECUTION
        )
        
        # 验证分块结果
        assert len(chunks) > 0
        
        # 检查是否有API端点分块
        api_chunks = [c for c in chunks if c.metadata.chunk_type == ChunkType.API_ENDPOINT]
        assert len(api_chunks) > 0
        
        # 验证API分块包含正确信息
        get_chunks = [c for c in api_chunks if "GET" in c.content]
        post_chunks = [c for c in api_chunks if "POST" in c.content]
        assert len(get_chunks) > 0
        assert len(post_chunks) > 0


class TestCategoryRestrictedVectorService:
    """分类限制向量服务测试"""
    
    def setup_method(self):
        """测试设置"""
        self.service = CategoryRestrictedVectorService()
        
        # Mock向量服务
        self.mock_vector_service = AsyncMock()
        self.service.vector_service = self.mock_vector_service
        
        # Mock分类服务
        self.mock_agent_service = AsyncMock()
        self.service.agent_category_service = self.mock_agent_service
    
    @pytest.mark.asyncio
    async def test_agent_restricted_search_success(self):
        """测试成功的智能体限制搜索"""
        # 设置Mock返回值
        self.mock_agent_service.validate_search_request.return_value = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "filtered_categories": ["diagnosis_knowledge"],
            "restrictions": {
                "chunk_types": ["symptom_description", "troubleshooting_step"],
                "max_results": 20,
                "min_score": 0.7
            }
        }
        
        self.mock_vector_service.search.return_value = [
            {
                "id": "chunk_1",
                "content": "网络故障排查步骤",
                "score": 0.85,
                "metadata": {
                    "category": "diagnosis_knowledge",
                    "chunk_type": "troubleshooting_step",
                    "document_id": "doc_1",
                    "weight": 1.5,
                    "keywords": ["网络", "故障", "排查"]
                }
            }
        ]
        
        self.mock_agent_service.log_search_request.return_value = True
        
        # 执行搜索
        result = await self.service.agent_restricted_search(
            agent_type=AgentType.DIAGNOSIS,
            query="网络故障排查",
            top_k=10,
            threshold=0.7
        )
        
        # 验证结果
        assert result["agent_type"] == "diagnosis"
        assert result["query"] == "网络故障排查"
        assert len(result["allowed_categories"]) == 1
        assert "diagnosis_knowledge" in result["allowed_categories"]
        assert len(result["results"]) > 0
        assert result["results"][0]["chunk_type"] == "troubleshooting_step"
    
    @pytest.mark.asyncio
    async def test_agent_restricted_search_invalid_request(self):
        """测试无效请求的智能体限制搜索"""
        # 设置Mock返回值
        self.mock_agent_service.validate_search_request.return_value = {
            "valid": False,
            "errors": ["Agent diagnosis is not allowed to access categories: ['execution_knowledge']"],
            "warnings": [],
            "filtered_categories": [],
            "restrictions": {}
        }
        
        # 执行搜索并期望异常
        with pytest.raises(Exception):  # 应该抛出HTTPException
            await self.service.agent_restricted_search(
                agent_type=AgentType.DIAGNOSIS,
                query="API调用",
                category_filter=["execution_knowledge"]
            )
    
    @pytest.mark.asyncio
    async def test_validate_agent_access(self):
        """测试智能体访问验证"""
        # 设置Mock返回值
        self.mock_agent_service.get_allowed_categories.return_value = [
            KnowledgeCategory.DIAGNOSIS_KNOWLEDGE
        ]
        
        # 测试有效访问
        has_access = await self.service.validate_agent_access(
            AgentType.DIAGNOSIS, 
            "diagnosis_knowledge"
        )
        assert has_access is True
        
        # 测试无效访问
        has_access = await self.service.validate_agent_access(
            AgentType.DIAGNOSIS, 
            "execution_knowledge"
        )
        assert has_access is False
    
    def test_filter_and_rank_results(self):
        """测试结果过滤和排序"""
        search_results = [
            {
                "id": "chunk_1",
                "content": "诊断内容",
                "score": 0.8,
                "metadata": {
                    "category": "diagnosis_knowledge",
                    "chunk_type": "troubleshooting_step",
                    "weight": 1.5
                }
            },
            {
                "id": "chunk_2", 
                "content": "执行内容",
                "score": 0.9,
                "metadata": {
                    "category": "execution_knowledge",  # 不在允许范围内
                    "chunk_type": "api_endpoint",
                    "weight": 1.0
                }
            }
        ]
        
        allowed_categories = ["diagnosis_knowledge"]
        restrictions = {
            "chunk_types": ["troubleshooting_step", "symptom_description"],
            "max_results": 10,
            "min_score": 0.7
        }
        
        filtered_results = self.service._filter_and_rank_results(
            search_results,
            AgentType.DIAGNOSIS,
            allowed_categories,
            restrictions,
            10
        )
        
        # 验证过滤结果
        assert len(filtered_results) == 1  # 只有诊断内容被保留
        assert filtered_results[0]["chunk_id"] == "chunk_1"


class TestIntegration:
    """集成测试"""
    
    @pytest.mark.asyncio 
    async def test_end_to_end_agent_search_flow(self):
        """测试端到端的智能体搜索流程"""
        # 这个测试需要完整的数据库和向量服务
        # 在实际环境中运行
        pass
    
    def test_chunking_strategy_consistency(self):
        """测试分块策略的一致性"""
        chunker = DocumentChunker()
        
        # 测试相同类型文档的策略一致性
        diagnosis_files = [
            ("网站故障诊断.md", "故障现象：网站无法访问"),
            ("network_troubleshooting.md", "Network connectivity issues"),
            ("系统诊断指南.md", "系统出现异常行为")
        ]
        
        strategies = []
        for filename, content in diagnosis_files:
            strategy = chunker.select_chunking_strategy(
                filename, content, 
                KnowledgeCategory.DIAGNOSIS_KNOWLEDGE, 
                AgentType.DIAGNOSIS
            )
            strategies.append(strategy)
        
        # 所有诊断文档应该使用相同的策略
        assert all(s == ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING for s in strategies)
    
    def test_agent_category_mapping_completeness(self):
        """测试智能体分类映射的完整性"""
        service = AgentCategoryService()
        
        # 验证每个智能体都有对应的默认映射
        for agent_type in AgentType:
            assert agent_type in service.default_mappings
            mapping = service.default_mappings[agent_type]
            assert "allowed_categories" in mapping
            assert "search_restrictions" in mapping
            assert len(mapping["allowed_categories"]) > 0


# 性能测试类
class TestPerformance:
    """性能测试"""
    
    def test_chunking_performance(self):
        """测试分块性能"""
        import time
        
        chunker = DocumentChunker()
        
        # 生成大文档内容
        large_content = """
        # 大型故障排查文档
        
        ## 故障现象
        系统出现严重性能问题
        """ + "\n".join([
            f"步骤{i}：执行检查操作{i}" + "详细描述" * 10 
            for i in range(1, 101)
        ]) + """
        
        ## 解决方案
        根据上述排查结果，采用相应的解决方案
        """
        
        start_time = time.time()
        chunks = chunker.chunk_document(
            content=large_content,
            filename="large_troubleshooting.md",
            category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
            agent_type=AgentType.DIAGNOSIS
        )
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # 验证性能要求（应该在合理时间内完成）
        assert processing_time < 5.0  # 5秒内完成
        assert len(chunks) > 0
        
        # 验证内存使用合理
        import sys
        chunk_sizes = [sys.getsizeof(chunk.content) for chunk in chunks]
        total_size = sum(chunk_sizes)
        assert total_size < 10 * 1024 * 1024  # 小于10MB
    
    @pytest.mark.asyncio
    async def test_search_validation_performance(self):
        """测试搜索验证性能"""
        import time
        
        service = AgentCategoryService()
        
        start_time = time.time()
        
        # 批量验证搜索请求
        for i in range(100):
            result = await service.validate_search_request(
                agent_type=AgentType.DIAGNOSIS,
                query=f"测试查询{i}",
                category_filter=["diagnosis_knowledge"]
            )
            assert result["valid"] is True
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # 验证性能要求
        assert processing_time < 2.0  # 100次验证在2秒内完成
        avg_time = processing_time / 100
        assert avg_time < 0.02  # 平均每次验证少于20ms


# 边界条件测试
class TestEdgeCases:
    """边界条件测试"""
    
    def test_empty_content_chunking(self):
        """测试空内容分块"""
        chunker = DocumentChunker()
        
        chunks = chunker.chunk_document(
            content="",
            filename="empty.md",
            category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
            agent_type=AgentType.DIAGNOSIS
        )
        
        assert isinstance(chunks, list)
        # 空内容可能返回空列表或包含空分块
    
    def test_very_long_query_validation(self):
        """测试超长查询验证"""
        service = AgentCategoryService()
        
        long_query = "测试查询" * 1000  # 超长查询
        
        # 验证应该处理超长查询而不崩溃
        asyncio.run(self._test_long_query(service, long_query))
    
    async def _test_long_query(self, service, query):
        """辅助方法：测试长查询"""
        result = await service.validate_search_request(
            agent_type=AgentType.DIAGNOSIS,
            query=query,
            category_filter=["diagnosis_knowledge"]
        )
        
        # 应该有警告但仍然有效
        assert "warnings" in result
    
    def test_special_characters_in_content(self):
        """测试包含特殊字符的内容"""
        chunker = DocumentChunker()
        
        content = """
        # 特殊字符测试 @#$%^&*()
        
        ## 故障现象 <>&'"
        包含特殊字符的描述：@#$%^&*()
        
        ## 排查步骤 []{}
        1. 检查配置文件 ~/.config/app.conf
        2. 运行命令 ps aux | grep app
        """
        
        chunks = chunker.chunk_document(
            content=content,
            filename="special_chars.md",
            category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
            agent_type=AgentType.DIAGNOSIS
        )
        
        assert len(chunks) > 0
        # 验证特殊字符被正确处理
        for chunk in chunks:
            assert len(chunk.content) > 0
            assert chunk.chunk_hash  # 哈希值应该被正确计算


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])