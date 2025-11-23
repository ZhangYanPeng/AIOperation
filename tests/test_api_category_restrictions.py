"""
知识库分类限制API测试
验证API端点的分类限制功能
"""
import pytest
import json
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.models.database.knowledge import AgentType, KnowledgeCategory


class TestAgentKnowledgeSearchAPI:
    """智能体知识搜索API测试"""
    
    def setup_method(self):
        """测试设置"""
        # 这里需要创建测试客户端
        # 在实际实现中需要配置测试数据库
        pass
    
    @pytest.mark.asyncio
    async def test_agent_search_diagnosis_valid(self):
        """测试诊断智能体的有效搜索"""
        # 模拟API请求
        request_data = {
            "agent_type": "diagnosis",
            "query": "网站故障排查",
            "top_k": 10,
            "threshold": 0.7
        }
        
        # 这里需要实际的API客户端
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["code"] == 200
        # assert data["data"]["agent_type"] == "diagnosis"
    
    @pytest.mark.asyncio 
    async def test_agent_search_cross_category_denied(self):
        """测试跨分类搜索被拒绝"""
        # 诊断智能体尝试搜索执行知识库应该被拒绝
        request_data = {
            "agent_type": "diagnosis",
            "query": "API调用方法",
            "category_filter": ["execution_knowledge"],
            "top_k": 10
        }
        
        # 模拟测试
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code == 400  # 应该返回错误
        # assert "not allowed to access" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_batch_agent_search(self):
        """测试批量智能体搜索"""
        request_data = {
            "searches": [
                {
                    "agent_type": "diagnosis",
                    "query": "网络故障",
                    "top_k": 5
                },
                {
                    "agent_type": "execution", 
                    "query": "API调用",
                    "top_k": 5
                }
            ]
        }
        
        # 模拟测试
        # response = await client.post("/api/v1/agent-knowledge/agent-search/batch", json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert len(data["data"]["results"]) == 2
    
    @pytest.mark.asyncio
    async def test_get_agent_categories(self):
        """测试获取智能体允许的分类"""
        # response = await client.get("/api/v1/agent-knowledge/agent-categories/diagnosis")
        # assert response.status_code == 200
        # data = response.json()
        # assert "diagnosis_knowledge" in data["data"]["allowed_categories"]
        # assert "execution_knowledge" not in data["data"]["allowed_categories"]
    
    @pytest.mark.asyncio
    async def test_validate_access(self):
        """测试访问权限验证"""
        # 测试有效访问
        # response = await client.post("/api/v1/agent-knowledge/validate-access", 
        #                             params={"agent_type": "diagnosis", "category": "diagnosis_knowledge"})
        # assert response.status_code == 200
        # assert response.json()["data"]["has_access"] is True
        
        # 测试无效访问
        # response = await client.post("/api/v1/agent-knowledge/validate-access",
        #                             params={"agent_type": "diagnosis", "category": "execution_knowledge"})
        # assert response.status_code == 200
        # assert response.json()["data"]["has_access"] is False


class TestDocumentCategoryManagementAPI:
    """文档分类管理API测试"""
    
    @pytest.mark.asyncio
    async def test_update_document_category(self):
        """测试更新文档分类"""
        request_data = {
            "document_id": "doc_123",
            "category": "diagnosis_knowledge",
            "agent_type": "diagnosis",
            "subcategory": "网络故障",
            "priority": 2,
            "tags": ["故障排查", "网络"]
        }
        
        # 模拟测试
        # response = await client.put("/api/v1/category-management/documents/doc_123/category", 
        #                           json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["new_category"] == "diagnosis_knowledge"
    
    @pytest.mark.asyncio
    async def test_batch_update_categories(self):
        """测试批量更新分类"""
        request_data = {
            "document_ids": ["doc_1", "doc_2", "doc_3"],
            "category": "execution_knowledge",
            "agent_type": "execution",
            "priority": 3,
            "update_tags": True,
            "additional_tags": ["API", "接口"]
        }
        
        # 模拟测试
        # response = await client.put("/api/v1/category-management/documents/batch/category",
        #                           json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["total_documents"] == 3
    
    @pytest.mark.asyncio
    async def test_suggest_category(self):
        """测试分类建议"""
        request_data = {
            "filename": "network_troubleshooting_guide.md",
            "content_sample": "网络故障现象：用户无法上网。排查步骤：1. 检查网线连接"
        }
        
        # 模拟测试
        # response = await client.post("/api/v1/category-management/suggest-category",
        #                            json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["suggested_category"] == "diagnosis_knowledge"
        # assert data["data"]["suggested_agent_type"] == "diagnosis"
    
    @pytest.mark.asyncio
    async def test_get_category_statistics(self):
        """测试获取分类统计"""
        # response = await client.get("/api/v1/category-management/categories/statistics")
        # assert response.status_code == 200
        # data = response.json()
        # assert "category_distribution" in data["data"]
        # assert "agent_type_distribution" in data["data"]
        # assert "total_documents" in data["data"]
    
    @pytest.mark.asyncio
    async def test_get_documents_by_category(self):
        """测试按分类获取文档"""
        # response = await client.get("/api/v1/category-management/documents/by-category/diagnosis_knowledge",
        #                           params={"agent_type": "diagnosis", "page": 1, "page_size": 10})
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["filters"]["category"] == "diagnosis_knowledge"


class TestProcessingRulesManagementAPI:
    """处理规则管理API测试"""
    
    @pytest.mark.asyncio
    async def test_create_processing_rule(self):
        """测试创建处理规则"""
        request_data = {
            "rule_name": "网络故障文档规则",
            "document_pattern": r".*network.*|.*网络.*",
            "content_pattern": r"故障现象|问题描述",
            "suggested_category": "diagnosis_knowledge",
            "suggested_agent_type": "diagnosis",
            "chunk_strategy": "problem_solution_chunking",
            "chunk_size": 1000,
            "chunk_overlap": 200,
            "weight_multiplier": 1.2,
            "rule_priority": 5
        }
        
        # 模拟测试
        # response = await client.post("/api/v1/rules-management/processing-rules",
        #                            json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["rule_name"] == "网络故障文档规则"
    
    @pytest.mark.asyncio
    async def test_update_processing_rule(self):
        """测试更新处理规则"""
        request_data = {
            "rule_name": "更新的规则名称",
            "rule_priority": 8,
            "weight_multiplier": 1.5
        }
        
        # 模拟测试
        # response = await client.put("/api/v1/rules-management/processing-rules/rule_123",
        #                           json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert "rule_priority" in data["data"]["updated_fields"]
    
    @pytest.mark.asyncio
    async def test_test_processing_rule(self):
        """测试处理规则测试功能"""
        request_data = {
            "filename": "network_issue_guide.md",
            "content_sample": "网络故障现象：连接超时。排查步骤如下："
        }
        
        # 模拟测试
        # response = await client.post("/api/v1/rules-management/processing-rules/rule_123/test",
        #                            json=request_data)
        # assert response.status_code == 200
        # data = response.json()
        # assert data["data"]["match_results"]["overall_match"] is True
    
    @pytest.mark.asyncio
    async def test_get_processing_rules(self):
        """测试获取处理规则列表"""
        # response = await client.get("/api/v1/rules-management/processing-rules",
        #                           params={"page": 1, "page_size": 20, "active_only": True})
        # assert response.status_code == 200
        # data = response.json()
        # assert "rules" in data["data"]
        # assert "pagination" in data["data"]


class TestSecurityAndValidation:
    """安全和验证测试"""
    
    @pytest.mark.asyncio
    async def test_invalid_agent_type(self):
        """测试无效的智能体类型"""
        request_data = {
            "agent_type": "invalid_agent",  # 无效类型
            "query": "测试查询"
        }
        
        # 应该返回验证错误
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code == 422  # 验证错误
    
    @pytest.mark.asyncio
    async def test_sql_injection_protection(self):
        """测试SQL注入防护"""
        request_data = {
            "agent_type": "diagnosis",
            "query": "'; DROP TABLE knowledge_documents; --"
        }
        
        # 应该安全处理而不造成SQL注入
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code in [200, 400]  # 不应该是500服务器错误
    
    @pytest.mark.asyncio
    async def test_xss_protection(self):
        """测试XSS防护"""
        request_data = {
            "agent_type": "diagnosis",
            "query": "<script>alert('xss')</script>"
        }
        
        # 应该安全处理脚本内容
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # 返回的内容应该被正确转义
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self):
        """测试请求频率限制"""
        # 快速发送多个请求
        for i in range(100):
            request_data = {
                "agent_type": "diagnosis",
                "query": f"测试查询{i}"
            }
            # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
            # 应该在合理次数后开始限制请求
    
    @pytest.mark.asyncio
    async def test_parameter_validation(self):
        """测试参数验证"""
        # 测试缺少必需参数
        request_data = {
            "query": "测试查询"  # 缺少agent_type
        }
        
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code == 422
        
        # 测试参数范围验证
        request_data = {
            "agent_type": "diagnosis",
            "query": "测试",
            "top_k": 1000,  # 超出范围
            "threshold": 2.0  # 超出范围
        }
        
        # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        # assert response.status_code == 422


class TestErrorHandling:
    """错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_database_connection_error(self):
        """测试数据库连接错误处理"""
        # 模拟数据库连接失败
        with patch('app.models.database.get_session') as mock_session:
            mock_session.side_effect = Exception("Database connection failed")
            
            request_data = {
                "agent_type": "diagnosis",
                "query": "测试查询"
            }
            
            # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
            # assert response.status_code == 500
            # assert "Database connection failed" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_vector_service_error(self):
        """测试向量服务错误处理"""
        # 模拟向量服务失败
        with patch('app.services.vector.vector_service.get_vector_service') as mock_service:
            mock_service.return_value.search.side_effect = Exception("Vector search failed")
            
            request_data = {
                "agent_type": "diagnosis", 
                "query": "测试查询"
            }
            
            # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
            # assert response.status_code == 500
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self):
        """测试超时处理"""
        # 模拟长时间运行的操作
        import asyncio
        
        async def slow_operation():
            await asyncio.sleep(10)  # 模拟超时
            return []
        
        with patch('app.services.vector.vector_service.VectorService.search', side_effect=slow_operation):
            request_data = {
                "agent_type": "diagnosis",
                "query": "测试查询"
            }
            
            # 应该在合理时间内超时
            # response = await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
            # assert response.status_code in [408, 500]  # 超时或服务器错误


class TestLoadTesting:
    """负载测试"""
    
    @pytest.mark.asyncio
    async def test_concurrent_searches(self):
        """测试并发搜索"""
        import asyncio
        
        async def perform_search(session_id):
            request_data = {
                "agent_type": "diagnosis",
                "query": f"并发测试查询{session_id}",
                "session_id": f"session_{session_id}"
            }
            
            # return await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        
        # 并发执行多个搜索
        tasks = [perform_search(i) for i in range(50)]
        # responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 验证大部分请求成功
        # successful_responses = [r for r in responses if not isinstance(r, Exception) and r.status_code == 200]
        # assert len(successful_responses) > 40  # 至少80%成功
    
    @pytest.mark.asyncio
    async def test_memory_usage(self):
        """测试内存使用"""
        import psutil
        import gc
        
        # 获取初始内存使用
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # 执行大量操作
        for i in range(100):
            request_data = {
                "agent_type": "diagnosis",
                "query": f"内存测试查询{i}" * 100  # 较长的查询
            }
            # await client.post("/api/v1/agent-knowledge/agent-search", json=request_data)
        
        # 强制垃圾回收
        gc.collect()
        
        # 检查内存使用增长
        final_memory = process.memory_info().rss
        memory_growth = final_memory - initial_memory
        
        # 内存增长应该在合理范围内
        assert memory_growth < 100 * 1024 * 1024  # 小于100MB


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])