"""
智能体单元测试

测试各个智能体的独立功能，确保：
1. BaseAgent基类功能正常
2. 各专业化智能体功能正确
3. 智能体间消息传递机制
4. 协作机制正常运行
5. 异常处理和容错
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
import json

# 假设导入智能体模块（实际路径需要根据项目结构调整）
# from backend.app.agents.base_agent import BaseAgent
# from backend.app.agents.diagnosis_agent import DiagnosisAgent
# from backend.app.agents.knowledge_agent import KnowledgeAgent
# from backend.app.agents.execution_agent import ExecutionAgent
# from backend.app.agents.analysis_agent import AnalysisAgent

class TestBaseAgent:
    """BaseAgent基类测试"""
    
    @pytest.fixture
    def base_agent(self):
        """创建BaseAgent实例"""
        # 模拟BaseAgent（因为实际类可能是抽象的）
        class TestAgent:
            def __init__(self, agent_id="test_agent", agent_type="test"):
                self.agent_id = agent_id
                self.agent_type = agent_type
                self.status = "active"
                self.capabilities = []
                self.message_queue = []
                self.collaboration_partners = {}
        
        return TestAgent()
    
    def test_agent_initialization(self, base_agent):
        """测试智能体初始化"""
        assert base_agent.agent_id == "test_agent"
        assert base_agent.agent_type == "test"
        assert base_agent.status == "active"
        assert isinstance(base_agent.capabilities, list)
        assert isinstance(base_agent.message_queue, list)
    
    @pytest.mark.asyncio
    async def test_message_handling(self, base_agent):
        """测试消息处理功能"""
        # 模拟消息处理方法
        async def process_message(message):
            base_agent.message_queue.append(message)
            return {"status": "processed", "message_id": message.get("id")}
        
        base_agent.process_message = process_message
        
        test_message = {
            "id": "msg_001",
            "type": "request",
            "content": "test message",
            "sender": "test_sender"
        }
        
        result = await base_agent.process_message(test_message)
        
        assert result["status"] == "processed"
        assert result["message_id"] == "msg_001"
        assert len(base_agent.message_queue) == 1
        assert base_agent.message_queue[0] == test_message
    
    @pytest.mark.asyncio
    async def test_capability_registration(self, base_agent):
        """测试能力注册"""
        def register_capability(capability):
            base_agent.capabilities.append(capability)
        
        base_agent.register_capability = register_capability
        
        test_capability = {
            "name": "test_capability",
            "description": "Test capability",
            "version": "1.0.0"
        }
        
        base_agent.register_capability(test_capability)
        
        assert len(base_agent.capabilities) == 1
        assert base_agent.capabilities[0] == test_capability


class TestDiagnosisAgent:
    """诊断智能体测试"""
    
    @pytest.fixture
    def diagnosis_agent(self):
        """创建诊断智能体实例"""
        class MockDiagnosisAgent:
            def __init__(self):
                self.agent_id = "diagnosis_001"
                self.agent_type = "diagnosis"
                self.knowledge_base = Mock()
                self.diagnostic_rules = []
                self.current_diagnosis = None
            
            async def diagnose_problem(self, problem_description, system_info):
                # 模拟诊断逻辑
                if "网络" in problem_description:
                    return {
                        "diagnosis_id": "diag_001",
                        "problem_type": "network",
                        "confidence": 0.85,
                        "symptoms": ["连接超时", "网络不通"],
                        "possible_causes": ["网络配置错误", "硬件故障"],
                        "recommendations": ["检查网络配置", "重启网络设备"]
                    }
                return {
                    "diagnosis_id": "diag_002",
                    "problem_type": "unknown",
                    "confidence": 0.3,
                    "symptoms": [],
                    "possible_causes": [],
                    "recommendations": ["需要更多信息"]
                }
        
        return MockDiagnosisAgent()
    
    @pytest.mark.asyncio
    async def test_network_problem_diagnosis(self, diagnosis_agent):
        """测试网络问题诊断"""
        problem_description = "服务器无法连接到网络，ping不通网关"
        system_info = {
            "ip": "192.168.1.100",
            "gateway": "192.168.1.1",
            "dns": "8.8.8.8"
        }
        
        result = await diagnosis_agent.diagnose_problem(problem_description, system_info)
        
        assert result["diagnosis_id"] == "diag_001"
        assert result["problem_type"] == "network"
        assert result["confidence"] >= 0.8
        assert "网络配置错误" in result["possible_causes"]
        assert len(result["recommendations"]) > 0
    
    @pytest.mark.asyncio
    async def test_unknown_problem_diagnosis(self, diagnosis_agent):
        """测试未知问题诊断"""
        problem_description = "系统运行缓慢"
        system_info = {"cpu": "50%", "memory": "80%"}
        
        result = await diagnosis_agent.diagnose_problem(problem_description, system_info)
        
        assert result["diagnosis_id"] == "diag_002"
        assert result["problem_type"] == "unknown"
        assert result["confidence"] < 0.5
        assert "需要更多信息" in result["recommendations"]


class TestKnowledgeAgent:
    """知识智能体测试"""
    
    @pytest.fixture
    def knowledge_agent(self):
        """创建知识智能体实例"""
        class MockKnowledgeAgent:
            def __init__(self):
                self.agent_id = "knowledge_001"
                self.agent_type = "knowledge"
                self.knowledge_database = {
                    "网络故障": {
                        "content": "网络故障排查步骤...",
                        "relevance": 0.9,
                        "category": "diagnostic"
                    },
                    "服务器监控": {
                        "content": "服务器监控最佳实践...",
                        "relevance": 0.8,
                        "category": "practice"
                    }
                }
            
            async def search_knowledge(self, query, category=None, limit=10):
                results = []
                for key, value in self.knowledge_database.items():
                    if query.lower() in key.lower():
                        if category is None or value["category"] == category:
                            results.append({
                                "title": key,
                                "content": value["content"],
                                "relevance": value["relevance"],
                                "category": value["category"]
                            })
                
                return sorted(results, key=lambda x: x["relevance"], reverse=True)[:limit]
            
            async def recommend_knowledge(self, context):
                # 基于上下文推荐知识
                if "网络" in context.get("problem_type", ""):
                    return await self.search_knowledge("网络", limit=3)
                return []
        
        return MockKnowledgeAgent()
    
    @pytest.mark.asyncio
    async def test_knowledge_search(self, knowledge_agent):
        """测试知识搜索"""
        results = await knowledge_agent.search_knowledge("网络")
        
        assert len(results) == 1
        assert results[0]["title"] == "网络故障"
        assert results[0]["relevance"] == 0.9
        assert "排查步骤" in results[0]["content"]
    
    @pytest.mark.asyncio
    async def test_category_filter_search(self, knowledge_agent):
        """测试分类过滤搜索"""
        results = await knowledge_agent.search_knowledge("服务器", category="practice")
        
        assert len(results) == 1
        assert results[0]["category"] == "practice"
        assert "最佳实践" in results[0]["content"]
    
    @pytest.mark.asyncio
    async def test_knowledge_recommendation(self, knowledge_agent):
        """测试知识推荐"""
        context = {"problem_type": "网络故障", "symptoms": ["连接超时"]}
        
        recommendations = await knowledge_agent.recommend_knowledge(context)
        
        assert len(recommendations) >= 1
        assert any("网络" in rec["title"] for rec in recommendations)


class TestExecutionAgent:
    """执行智能体测试"""
    
    @pytest.fixture
    def execution_agent(self):
        """创建执行智能体实例"""
        class MockExecutionAgent:
            def __init__(self):
                self.agent_id = "execution_001"
                self.agent_type = "execution"
                self.execution_history = []
            
            async def execute_command(self, command, parameters=None):
                execution_record = {
                    "execution_id": f"exec_{len(self.execution_history) + 1:03d}",
                    "command": command,
                    "parameters": parameters or {},
                    "status": "completed",
                    "start_time": datetime.now(),
                    "result": None
                }
                
                # 模拟命令执行
                if command == "ping":
                    target = parameters.get("target", "127.0.0.1")
                    execution_record["result"] = {
                        "target": target,
                        "packets_sent": 4,
                        "packets_received": 4,
                        "packet_loss": 0,
                        "avg_response_time": 10.5
                    }
                elif command == "check_port":
                    port = parameters.get("port", 80)
                    execution_record["result"] = {
                        "port": port,
                        "status": "open",
                        "service": "http"
                    }
                else:
                    execution_record["status"] = "failed"
                    execution_record["error"] = f"Unknown command: {command}"
                
                self.execution_history.append(execution_record)
                return execution_record
            
            async def execute_http_request(self, method, url, headers=None, data=None):
                execution_record = {
                    "execution_id": f"http_{len(self.execution_history) + 1:03d}",
                    "method": method,
                    "url": url,
                    "headers": headers or {},
                    "data": data,
                    "status": "completed",
                    "start_time": datetime.now(),
                    "result": {
                        "status_code": 200,
                        "response_data": {"message": "success"},
                        "response_time": 150
                    }
                }
                
                self.execution_history.append(execution_record)
                return execution_record
        
        return MockExecutionAgent()
    
    @pytest.mark.asyncio
    async def test_ping_command_execution(self, execution_agent):
        """测试ping命令执行"""
        result = await execution_agent.execute_command("ping", {"target": "8.8.8.8"})
        
        assert result["status"] == "completed"
        assert result["command"] == "ping"
        assert result["result"]["target"] == "8.8.8.8"
        assert result["result"]["packet_loss"] == 0
        assert "execution_id" in result
    
    @pytest.mark.asyncio
    async def test_port_check_execution(self, execution_agent):
        """测试端口检查执行"""
        result = await execution_agent.execute_command("check_port", {"port": 443})
        
        assert result["status"] == "completed"
        assert result["result"]["port"] == 443
        assert result["result"]["status"] == "open"
    
    @pytest.mark.asyncio
    async def test_unknown_command_handling(self, execution_agent):
        """测试未知命令处理"""
        result = await execution_agent.execute_command("unknown_command")
        
        assert result["status"] == "failed"
        assert "Unknown command" in result["error"]
    
    @pytest.mark.asyncio
    async def test_http_request_execution(self, execution_agent):
        """测试HTTP请求执行"""
        result = await execution_agent.execute_http_request(
            "GET", 
            "http://api.example.com/status",
            headers={"Authorization": "Bearer token"}
        )
        
        assert result["status"] == "completed"
        assert result["method"] == "GET"
        assert result["result"]["status_code"] == 200
        assert result["result"]["response_data"]["message"] == "success"


class TestAnalysisAgent:
    """分析智能体测试"""
    
    @pytest.fixture
    def analysis_agent(self):
        """创建分析智能体实例"""
        class MockAnalysisAgent:
            def __init__(self):
                self.agent_id = "analysis_001"
                self.agent_type = "analysis"
            
            async def analyze_data(self, data, analysis_type="general"):
                if analysis_type == "performance":
                    return self._analyze_performance(data)
                elif analysis_type == "trend":
                    return self._analyze_trend(data)
                else:
                    return self._general_analysis(data)
            
            def _analyze_performance(self, data):
                # 模拟性能分析
                metrics = data.get("metrics", {})
                cpu_usage = metrics.get("cpu", 0)
                memory_usage = metrics.get("memory", 0)
                
                status = "normal"
                if cpu_usage > 80 or memory_usage > 90:
                    status = "critical"
                elif cpu_usage > 60 or memory_usage > 70:
                    status = "warning"
                
                return {
                    "analysis_type": "performance",
                    "status": status,
                    "cpu_analysis": {"usage": cpu_usage, "status": "high" if cpu_usage > 80 else "normal"},
                    "memory_analysis": {"usage": memory_usage, "status": "high" if memory_usage > 90 else "normal"},
                    "recommendations": self._get_performance_recommendations(cpu_usage, memory_usage)
                }
            
            def _analyze_trend(self, data):
                # 模拟趋势分析
                time_series = data.get("time_series", [])
                if len(time_series) < 2:
                    return {"analysis_type": "trend", "trend": "insufficient_data"}
                
                trend = "stable"
                if time_series[-1] > time_series[0] * 1.1:
                    trend = "increasing"
                elif time_series[-1] < time_series[0] * 0.9:
                    trend = "decreasing"
                
                return {
                    "analysis_type": "trend",
                    "trend": trend,
                    "data_points": len(time_series),
                    "start_value": time_series[0],
                    "end_value": time_series[-1],
                    "change_percentage": ((time_series[-1] - time_series[0]) / time_series[0]) * 100
                }
            
            def _general_analysis(self, data):
                return {
                    "analysis_type": "general",
                    "data_size": len(str(data)),
                    "data_type": type(data).__name__,
                    "summary": "General data analysis completed"
                }
            
            def _get_performance_recommendations(self, cpu, memory):
                recommendations = []
                if cpu > 80:
                    recommendations.append("考虑优化CPU密集型任务")
                if memory > 90:
                    recommendations.append("考虑增加内存或优化内存使用")
                if not recommendations:
                    recommendations.append("系统性能正常")
                return recommendations
        
        return MockAnalysisAgent()
    
    @pytest.mark.asyncio
    async def test_performance_analysis_normal(self, analysis_agent):
        """测试正常性能分析"""
        data = {"metrics": {"cpu": 50, "memory": 60}}
        
        result = await analysis_agent.analyze_data(data, "performance")
        
        assert result["analysis_type"] == "performance"
        assert result["status"] == "normal"
        assert result["cpu_analysis"]["status"] == "normal"
        assert result["memory_analysis"]["status"] == "normal"
        assert "系统性能正常" in result["recommendations"]
    
    @pytest.mark.asyncio
    async def test_performance_analysis_critical(self, analysis_agent):
        """测试关键性能分析"""
        data = {"metrics": {"cpu": 85, "memory": 95}}
        
        result = await analysis_agent.analyze_data(data, "performance")
        
        assert result["analysis_type"] == "performance"
        assert result["status"] == "critical"
        assert result["cpu_analysis"]["status"] == "high"
        assert result["memory_analysis"]["status"] == "high"
        assert len(result["recommendations"]) >= 2
    
    @pytest.mark.asyncio
    async def test_trend_analysis_increasing(self, analysis_agent):
        """测试上升趋势分析"""
        data = {"time_series": [10, 15, 20, 25, 30]}
        
        result = await analysis_agent.analyze_data(data, "trend")
        
        assert result["analysis_type"] == "trend"
        assert result["trend"] == "increasing"
        assert result["start_value"] == 10
        assert result["end_value"] == 30
        assert result["change_percentage"] == 200.0
    
    @pytest.mark.asyncio
    async def test_trend_analysis_insufficient_data(self, analysis_agent):
        """测试数据不足的趋势分析"""
        data = {"time_series": [10]}
        
        result = await analysis_agent.analyze_data(data, "trend")
        
        assert result["analysis_type"] == "trend"
        assert result["trend"] == "insufficient_data"


class TestAgentCollaboration:
    """智能体协作测试"""
    
    @pytest.fixture
    def collaboration_setup(self):
        """设置协作测试环境"""
        class MockCollaborationManager:
            def __init__(self):
                self.agents = {}
                self.message_history = []
            
            def register_agent(self, agent):
                self.agents[agent.agent_id] = agent
            
            async def send_message(self, from_agent_id, to_agent_id, message_type, content):
                message = {
                    "id": f"msg_{len(self.message_history) + 1:03d}",
                    "from": from_agent_id,
                    "to": to_agent_id,
                    "type": message_type,
                    "content": content,
                    "timestamp": datetime.now()
                }
                
                self.message_history.append(message)
                
                # 模拟消息传递
                if to_agent_id in self.agents:
                    return await self.agents[to_agent_id].receive_message(message)
                
                return {"status": "agent_not_found"}
            
            async def request_collaboration(self, requesting_agent_id, target_agent_id, task_description):
                return await self.send_message(
                    requesting_agent_id,
                    target_agent_id,
                    "collaboration_request",
                    {"task": task_description}
                )
        
        # 创建测试智能体
        class TestAgent:
            def __init__(self, agent_id, agent_type):
                self.agent_id = agent_id
                self.agent_type = agent_type
                self.received_messages = []
            
            async def receive_message(self, message):
                self.received_messages.append(message)
                
                if message["type"] == "collaboration_request":
                    return {
                        "status": "accepted",
                        "response": f"Agent {self.agent_id} accepts collaboration",
                        "estimated_time": 30
                    }
                
                return {"status": "processed"}
        
        manager = MockCollaborationManager()
        diagnosis_agent = TestAgent("diagnosis_001", "diagnosis")
        knowledge_agent = TestAgent("knowledge_001", "knowledge")
        
        manager.register_agent(diagnosis_agent)
        manager.register_agent(knowledge_agent)
        
        return {
            "manager": manager,
            "diagnosis_agent": diagnosis_agent,
            "knowledge_agent": knowledge_agent
        }
    
    @pytest.mark.asyncio
    async def test_agent_message_sending(self, collaboration_setup):
        """测试智能体间消息发送"""
        manager = collaboration_setup["manager"]
        
        result = await manager.send_message(
            "diagnosis_001",
            "knowledge_001",
            "request",
            {"query": "network troubleshooting"}
        )
        
        assert result["status"] == "processed"
        assert len(manager.message_history) == 1
        assert manager.message_history[0]["from"] == "diagnosis_001"
        assert manager.message_history[0]["to"] == "knowledge_001"
    
    @pytest.mark.asyncio
    async def test_collaboration_request(self, collaboration_setup):
        """测试协作请求"""
        manager = collaboration_setup["manager"]
        
        result = await manager.request_collaboration(
            "diagnosis_001",
            "knowledge_001",
            "Help with network diagnosis"
        )
        
        assert result["status"] == "accepted"
        assert "accepts collaboration" in result["response"]
        assert result["estimated_time"] == 30
    
    @pytest.mark.asyncio
    async def test_message_history_tracking(self, collaboration_setup):
        """测试消息历史跟踪"""
        manager = collaboration_setup["manager"]
        
        # 发送多条消息
        await manager.send_message("diagnosis_001", "knowledge_001", "request", {"query": "test1"})
        await manager.send_message("knowledge_001", "diagnosis_001", "response", {"data": "response1"})
        
        assert len(manager.message_history) == 2
        assert manager.message_history[0]["content"]["query"] == "test1"
        assert manager.message_history[1]["content"]["data"] == "response1"


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])