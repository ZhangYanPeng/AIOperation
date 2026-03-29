"""
智能运维系统集成测试
验证智能体间协作和端到端流程
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

from backend.app.agents.base_agent import BaseAgent, AgentMessage
from backend.app.agents.diagnosis_agent import DiagnosisAgent
from backend.app.agents.knowledge_agent import KnowledgeAgent
from backend.app.agents.execution_agent import ExecutionAgent
from backend.app.agents.analysis_agent import AnalysisAgent

from backend.app.services.knowledge_service import KnowledgeService
from backend.app.services.execution_service import ExecutionService
from backend.app.services.session_service import SessionService
from backend.app.services.agent_service import AgentService

class TestAgentCollaboration:
    """测试智能体协作机制"""
    
    @pytest.fixture
    async def agent_service(self):
        """创建智能体服务Mock"""
        service = AsyncMock(spec=AgentService)
        return service
    
    @pytest.fixture
    async def knowledge_service(self):
        """创建知识库服务Mock"""
        service = AsyncMock(spec=KnowledgeService)
        return service
    
    @pytest.fixture
    async def execution_service(self):
        """创建执行服务Mock"""
        service = AsyncMock(spec=ExecutionService)
        return service
    
    @pytest.fixture
    async def session_service(self):
        """创建会话服务Mock"""
        service = AsyncMock(spec=SessionService)
        return service
    
    @pytest.fixture
    async def diagnosis_agent(self, agent_service, knowledge_service):
        """创建诊断智能体"""
        agent = DiagnosisAgent("diag_001", "诊断智能体")
        agent.agent_service = agent_service
        agent.knowledge_service = knowledge_service
        return agent
    
    @pytest.fixture
    async def knowledge_agent(self, knowledge_service):
        """创建知识智能体"""
        agent = KnowledgeAgent("know_001", "知识智能体")
        agent.knowledge_service = knowledge_service
        return agent
    
    @pytest.fixture
    async def execution_agent(self, execution_service):
        """创建执行智能体"""
        agent = ExecutionAgent("exec_001", "执行智能体")
        agent.execution_service = execution_service
        return agent
    
    @pytest.fixture
    async def analysis_agent(self, agent_service):
        """创建分析智能体"""
        agent = AnalysisAgent("anal_001", "分析智能体")
        agent.agent_service = agent_service
        return agent

    @pytest.mark.asyncio
    async def test_agent_message_passing(self, diagnosis_agent, knowledge_agent):
        """测试智能体间消息传递"""
        # 准备测试数据
        message = AgentMessage(
            sender_id="diag_001",
            receiver_id="know_001",
            message_type="knowledge_request",
            content={
                "query": "网络连接故障排查步骤",
                "context": {"problem_type": "network"}
            }
        )
        
        # Mock知识智能体响应
        knowledge_agent.knowledge_service.search_knowledge.return_value = {
            "results": [
                {
                    "id": "kb_001",
                    "title": "网络连接故障排查指南",
                    "content": "1. 检查网络连接 2. 检查IP配置 3. 检查DNS设置",
                    "relevance_score": 0.95
                }
            ]
        }
        
        # 发送消息
        await diagnosis_agent.send_message(message)
        
        # 验证消息处理
        response = await knowledge_agent.handle_message(message)
        
        assert response["status"] == "success"
        assert "knowledge_results" in response
        assert len(response["knowledge_results"]) > 0

    @pytest.mark.asyncio
    async def test_collaborative_diagnosis_workflow(self, diagnosis_agent, knowledge_agent, execution_agent, analysis_agent):
        """测试协作诊断工作流程"""
        # 准备问题描述
        problem_description = "局域网内多台设备无法访问互联网，但设备间可以相互ping通"
        system_info = {
            "network_config": {
                "gateway": "192.168.1.1",
                "dns_servers": ["8.8.8.8", "114.114.114.114"],
                "affected_devices": ["192.168.1.100", "192.168.1.101", "192.168.1.102"]
            }
        }
        
        # Mock各智能体的响应
        knowledge_agent.knowledge_service.search_knowledge.return_value = {
            "results": [
                {
                    "id": "kb_network_001",
                    "title": "局域网互联网访问故障排查",
                    "content": "常见原因：网关配置错误、DNS设置问题、防火墙阻拦",
                    "troubleshooting_steps": [
                        "检查网关连通性",
                        "验证DNS解析",
                        "检查防火墙设置"
                    ]
                }
            ]
        }
        
        execution_agent.execution_service.execute_diagnostic_command.return_value = {
            "command": "ping 192.168.1.1",
            "result": {
                "success": True,
                "output": "PING 192.168.1.1: 64 bytes from 192.168.1.1: time=1ms",
                "exit_code": 0
            }
        }
        
        analysis_agent.agent_service.get_historical_cases.return_value = {
            "similar_cases": [
                {
                    "case_id": "case_001",
                    "problem": "类似的网络访问问题",
                    "solution": "更新DNS服务器配置",
                    "success_rate": 0.85
                }
            ]
        }
        
        # 1. 诊断智能体开始分析
        diagnosis_result = await diagnosis_agent.diagnose_problem(problem_description, system_info)
        
        # 2. 请求知识库支持
        knowledge_request = AgentMessage(
            sender_id="diag_001",
            receiver_id="know_001",
            message_type="knowledge_request",
            content={"query": "局域网互联网访问故障", "context": diagnosis_result}
        )
        knowledge_response = await knowledge_agent.handle_message(knowledge_request)
        
        # 3. 执行诊断命令
        execution_request = AgentMessage(
            sender_id="diag_001",
            receiver_id="exec_001",
            message_type="execution_request",
            content={
                "commands": ["ping 192.168.1.1", "nslookup google.com"],
                "context": diagnosis_result
            }
        )
        execution_response = await execution_agent.handle_message(execution_request)
        
        # 4. 分析历史案例
        analysis_request = AgentMessage(
            sender_id="diag_001",
            receiver_id="anal_001",
            message_type="analysis_request",
            content={
                "problem_signature": diagnosis_result["problem_signature"],
                "context": diagnosis_result
            }
        )
        analysis_response = await analysis_agent.handle_message(analysis_request)
        
        # 验证协作结果
        assert diagnosis_result["diagnosis_id"] is not None
        assert knowledge_response["status"] == "success"
        assert execution_response["status"] == "success"
        assert analysis_response["status"] == "success"
        
        # 验证协作数据流
        assert "knowledge_results" in knowledge_response
        assert "execution_results" in execution_response
        assert "analysis_results" in analysis_response


class TestEndToEndWorkflow:
    """测试端到端工作流程"""
    
    @pytest.fixture
    async def session_context(self):
        """创建会话上下文"""
        return {
            "session_id": "sess_001",
            "user_id": "user_001",
            "organization_id": "org_001",
            "problem_description": "网络故障导致办公系统无法访问",
            "system_info": {
                "network_topology": "192.168.1.0/24",
                "critical_services": ["OA系统", "财务系统", "邮件服务器"],
                "affected_users": 50
            },
            "urgency_level": "high"
        }
    
    @pytest.fixture
    async def mock_services(self):
        """创建所有服务的Mock"""
        return {
            "knowledge_service": AsyncMock(spec=KnowledgeService),
            "execution_service": AsyncMock(spec=ExecutionService),
            "session_service": AsyncMock(spec=SessionService),
            "agent_service": AsyncMock(spec=AgentService)
        }

    @pytest.mark.asyncio
    async def test_complete_network_diagnosis_workflow(self, session_context, mock_services):
        """测试完整的网络诊断工作流程"""
        # 初始化所有智能体
        agents = {
            "diagnosis": DiagnosisAgent("diag_001", "诊断智能体"),
            "knowledge": KnowledgeAgent("know_001", "知识智能体"),
            "execution": ExecutionAgent("exec_001", "执行智能体"),
            "analysis": AnalysisAgent("anal_001", "分析智能体")
        }
        
        # 注入服务依赖
        for agent in agents.values():
            for service_name, service_mock in mock_services.items():
                setattr(agent, service_name, service_mock)
        
        # Mock服务响应
        mock_services["knowledge_service"].search_knowledge.return_value = {
            "results": [
                {
                    "id": "kb_001",
                    "title": "企业网络故障应急处理流程",
                    "content": "1.故障定位 2.影响评估 3.应急措施 4.根因分析 5.永久修复",
                    "priority_actions": ["隔离故障点", "启用备用链路", "通知相关用户"]
                }
            ]
        }
        
        mock_services["execution_service"].execute_http_request.return_value = {
            "endpoint": "/api/network/status",
            "response": {
                "status_code": 200,
                "data": {
                    "gateway_status": "online",
                    "dns_status": "degraded",
                    "external_connectivity": "failed"
                }
            }
        }
        
        mock_services["session_service"].update_context.return_value = {
            "status": "success",
            "context_updated": True
        }
        
        mock_services["agent_service"].log_agent_action.return_value = {
            "action_id": "action_001",
            "logged": True
        }
        
        # 步骤1: 创建诊断会话
        session_result = await mock_services["session_service"].create_session(session_context)
        
        # 步骤2: 诊断智能体分析问题
        diagnosis_result = await agents["diagnosis"].diagnose_problem(
            session_context["problem_description"],
            session_context["system_info"]
        )
        
        # 步骤3: 协作获取知识支持
        knowledge_message = AgentMessage(
            sender_id="diag_001",
            receiver_id="know_001",
            message_type="knowledge_request",
            content={
                "query": "企业网络故障应急处理",
                "urgency": session_context["urgency_level"],
                "context": diagnosis_result
            }
        )
        knowledge_result = await agents["knowledge"].handle_message(knowledge_message)
        
        # 步骤4: 执行自动化检测
        execution_message = AgentMessage(
            sender_id="diag_001",
            receiver_id="exec_001",
            message_type="execution_request",
            content={
                "api_calls": [
                    {"endpoint": "/api/network/status", "method": "GET"},
                    {"endpoint": "/api/network/topology", "method": "GET"}
                ],
                "diagnostic_commands": [
                    "ping gateway",
                    "traceroute external_host"
                ]
            }
        )
        execution_result = await agents["execution"].handle_message(execution_message)
        
        # 步骤5: 分析和建议生成
        analysis_message = AgentMessage(
            sender_id="diag_001",
            receiver_id="anal_001",
            message_type="analysis_request",
            content={
                "diagnosis_data": diagnosis_result,
                "knowledge_data": knowledge_result,
                "execution_data": execution_result,
                "session_context": session_context
            }
        )
        analysis_result = await agents["analysis"].handle_message(analysis_message)
        
        # 步骤6: 更新会话上下文
        await mock_services["session_service"].update_context(
            session_context["session_id"],
            {
                "diagnosis": diagnosis_result,
                "knowledge": knowledge_result,
                "execution": execution_result,
                "analysis": analysis_result,
                "workflow_status": "completed"
            }
        )
        
        # 验证工作流程结果
        assert diagnosis_result["status"] == "completed"
        assert knowledge_result["status"] == "success"
        assert execution_result["status"] == "success"
        assert analysis_result["status"] == "success"
        
        # 验证服务调用
        mock_services["knowledge_service"].search_knowledge.assert_called()
        mock_services["execution_service"].execute_http_request.assert_called()
        mock_services["session_service"].update_context.assert_called()

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, session_context, mock_services):
        """测试错误处理和恢复机制"""
        # 创建诊断智能体
        diagnosis_agent = DiagnosisAgent("diag_001", "诊断智能体")
        execution_agent = ExecutionAgent("exec_001", "执行智能体")
        
        # 注入服务
        diagnosis_agent.agent_service = mock_services["agent_service"]
        execution_agent.execution_service = mock_services["execution_service"]
        
        # Mock执行服务失败
        mock_services["execution_service"].execute_http_request.side_effect = Exception("网络接口调用失败")
        
        # 创建执行消息
        execution_message = AgentMessage(
            sender_id="diag_001",
            receiver_id="exec_001",
            message_type="execution_request",
            content={
                "api_calls": [{"endpoint": "/api/network/status", "method": "GET"}]
            }
        )
        
        # 执行并处理错误
        execution_result = await execution_agent.handle_message(execution_message)
        
        # 验证错误处理
        assert execution_result["status"] == "error"
        assert "error_message" in execution_result
        assert "fallback_actions" in execution_result
        
        # 验证恢复机制
        assert execution_result["fallback_actions"] is not None

    @pytest.mark.asyncio
    async def test_concurrent_agent_processing(self, mock_services):
        """测试并发智能体处理能力"""
        # 创建多个智能体
        agents = [
            DiagnosisAgent(f"diag_{i:03d}", f"诊断智能体{i}")
            for i in range(5)
        ]
        
        # 注入服务
        for agent in agents:
            agent.agent_service = mock_services["agent_service"]
        
        mock_services["agent_service"].log_agent_action.return_value = {
            "action_id": "action_001",
            "logged": True
        }
        
        # 创建并发任务
        tasks = []
        for i, agent in enumerate(agents):
            task = agent.diagnose_problem(
                f"并发问题测试 {i}",
                {"test_data": f"data_{i}"}
            )
            tasks.append(task)
        
        # 并发执行
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 验证并发执行结果
        successful_results = [r for r in results if not isinstance(r, Exception)]
        assert len(successful_results) == 5
        
        for result in successful_results:
            assert result["status"] == "completed"
            assert "diagnosis_id" in result


class TestDataFlowValidation:
    """测试数据流验证"""
    
    @pytest.mark.asyncio
    async def test_session_context_propagation(self):
        """测试会话上下文传播"""
        # 创建初始上下文
        initial_context = {
            "session_id": "sess_001",
            "problem_type": "network",
            "severity": "high",
            "timestamp": datetime.now().isoformat()
        }
        
        # 模拟上下文在智能体间传播
        context_chain = []
        
        # 诊断智能体处理
        diagnosis_context = initial_context.copy()
        diagnosis_context.update({
            "diagnosis_result": "网络连接异常",
            "recommended_actions": ["检查网关", "验证DNS"]
        })
        context_chain.append(diagnosis_context)
        
        # 知识智能体处理
        knowledge_context = diagnosis_context.copy()
        knowledge_context.update({
            "knowledge_sources": ["kb_001", "kb_002"],
            "confidence_score": 0.92
        })
        context_chain.append(knowledge_context)
        
        # 执行智能体处理
        execution_context = knowledge_context.copy()
        execution_context.update({
            "executed_commands": ["ping", "traceroute"],
            "execution_results": {"ping": "success", "traceroute": "timeout"}
        })
        context_chain.append(execution_context)
        
        # 验证上下文完整性
        for context in context_chain:
            assert context["session_id"] == "sess_001"
            assert context["problem_type"] == "network"
            assert context["severity"] == "high"
        
        # 验证上下文增量
        assert "diagnosis_result" in context_chain[0]
        assert "knowledge_sources" in context_chain[1]
        assert "executed_commands" in context_chain[2]

    @pytest.mark.asyncio
    async def test_message_serialization(self):
        """测试消息序列化"""
        # 创建复杂消息
        complex_message = AgentMessage(
            sender_id="diag_001",
            receiver_id="exec_001",
            message_type="execution_request",
            content={
                "nested_data": {
                    "level1": {
                        "level2": ["item1", "item2"],
                        "timestamp": datetime.now()
                    }
                },
                "large_list": list(range(1000))
            },
            metadata={
                "priority": "high",
                "timeout": 30,
                "retry_count": 3
            }
        )
        
        # 序列化测试
        serialized = complex_message.to_dict()
        assert isinstance(serialized, dict)
        assert serialized["sender_id"] == "diag_001"
        assert serialized["receiver_id"] == "exec_001"
        assert "content" in serialized
        assert "metadata" in serialized
        
        # 反序列化测试
        deserialized = AgentMessage.from_dict(serialized)
        assert deserialized.sender_id == complex_message.sender_id
        assert deserialized.receiver_id == complex_message.receiver_id
        assert deserialized.message_type == complex_message.message_type


if __name__ == "__main__":
    pytest.main([__file__, "-v"])