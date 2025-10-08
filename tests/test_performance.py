"""
智能运维系统性能压力测试
验证并发处理能力和系统性能指标
"""

import pytest
import asyncio
import time
import json
import statistics
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List, Tuple
import random

from backend.app.agents.base_agent import BaseAgent, AgentMessage
from backend.app.agents.diagnosis_agent import DiagnosisAgent
from backend.app.agents.knowledge_agent import KnowledgeAgent
from backend.app.agents.execution_agent import ExecutionAgent
from backend.app.agents.analysis_agent import AnalysisAgent

from backend.app.services.knowledge_service import KnowledgeService
from backend.app.services.execution_service import ExecutionService
from backend.app.services.session_service import SessionService
from backend.app.services.agent_service import AgentService


class PerformanceMetrics:
    """性能指标收集器"""
    
    def __init__(self):
        self.response_times = []
        self.success_count = 0
        self.error_count = 0
        self.throughput_data = []
        self.memory_usage = []
        self.cpu_usage = []
        self.concurrent_sessions = []
    
    def record_response_time(self, duration: float):
        """记录响应时间"""
        self.response_times.append(duration)
    
    def record_success(self):
        """记录成功次数"""
        self.success_count += 1
    
    def record_error(self):
        """记录错误次数"""
        self.error_count += 1
    
    def record_throughput(self, timestamp: datetime, count: int):
        """记录吞吐量"""
        self.throughput_data.append({"timestamp": timestamp, "count": count})
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取性能统计数据"""
        if not self.response_times:
            return {"error": "无性能数据"}
        
        return {
            "response_time": {
                "min": min(self.response_times),
                "max": max(self.response_times),
                "mean": statistics.mean(self.response_times),
                "median": statistics.median(self.response_times),
                "p95": statistics.quantiles(self.response_times, n=20)[18],  # 95th percentile
                "p99": statistics.quantiles(self.response_times, n=100)[98]  # 99th percentile
            },
            "success_rate": self.success_count / (self.success_count + self.error_count) * 100,
            "total_requests": self.success_count + self.error_count,
            "error_rate": self.error_count / (self.success_count + self.error_count) * 100,
            "throughput": {
                "requests_per_second": len(self.response_times) / sum(self.response_times) if self.response_times else 0
            }
        }


class TestPerformanceAndLoad:
    """性能和负载测试套件"""
    
    @pytest.fixture
    async def performance_metrics(self):
        """性能指标收集器"""
        return PerformanceMetrics()
    
    @pytest.fixture
    async def agent_pool(self):
        """智能体池"""
        agents = {}
        
        # 创建多个智能体实例
        for i in range(10):
            agents[f"diagnosis_{i}"] = DiagnosisAgent(f"diag_{i:03d}", f"诊断智能体{i}")
            agents[f"knowledge_{i}"] = KnowledgeAgent(f"know_{i:03d}", f"知识智能体{i}")
            agents[f"execution_{i}"] = ExecutionAgent(f"exec_{i:03d}", f"执行智能体{i}")
            agents[f"analysis_{i}"] = AnalysisAgent(f"anal_{i:03d}", f"分析智能体{i}")
        
        # 为所有智能体注入Mock服务
        for agent in agents.values():
            agent.knowledge_service = AsyncMock(spec=KnowledgeService)
            agent.execution_service = AsyncMock(spec=ExecutionService)
            agent.session_service = AsyncMock(spec=SessionService)
            agent.agent_service = AsyncMock(spec=AgentService)
        
        return agents
    
    @pytest.fixture
    async def mock_network_problems(self):
        """模拟网络问题数据集"""
        problems = [
            {
                "description": f"网络故障问题 {i}",
                "type": random.choice(["connectivity", "performance", "security", "configuration"]),
                "severity": random.choice(["low", "medium", "high", "critical"]),
                "affected_devices": [f"192.168.1.{100+j}" for j in range(random.randint(1, 10))],
                "symptoms": {
                    "ping_loss": random.uniform(0, 100),
                    "latency": random.uniform(1, 500),
                    "bandwidth_util": random.uniform(0, 100)
                }
            }
            for i in range(1000)  # 生成1000个测试问题
        ]
        return problems

    @pytest.mark.asyncio
    async def test_concurrent_diagnosis_load(self, agent_pool, mock_network_problems, performance_metrics):
        """测试并发诊断负载"""
        diagnosis_agents = [agent for name, agent in agent_pool.items() if name.startswith("diagnosis_")]
        
        # 配置Mock响应
        for agent in diagnosis_agents:
            agent.agent_service.log_agent_action.return_value = {"action_id": "action_001", "logged": True}
        
        async def diagnose_problem(agent: DiagnosisAgent, problem: Dict[str, Any]) -> Tuple[float, bool]:
            """执行诊断并记录性能"""
            start_time = time.time()
            try:
                result = await agent.diagnose_problem(
                    problem["description"],
                    {"problem_data": problem}
                )
                duration = time.time() - start_time
                return duration, True
            except Exception as e:
                duration = time.time() - start_time
                return duration, False
        
        # 并发测试配置
        concurrent_levels = [10, 25, 50, 100, 200]
        results = {}
        
        for concurrent_count in concurrent_levels:
            print(f"\n测试并发级别: {concurrent_count}")
            
            # 选择测试问题
            test_problems = mock_network_problems[:concurrent_count]
            
            # 创建并发任务
            tasks = []
            for i, problem in enumerate(test_problems):
                agent = diagnosis_agents[i % len(diagnosis_agents)]
                task = diagnose_problem(agent, problem)
                tasks.append(task)
            
            # 执行并发测试
            test_start_time = time.time()
            task_results = await asyncio.gather(*tasks, return_exceptions=True)
            test_duration = time.time() - test_start_time
            
            # 统计结果
            successful_tasks = [r for r in task_results if not isinstance(r, Exception) and r[1]]
            failed_tasks = [r for r in task_results if isinstance(r, Exception) or not r[1]]
            
            response_times = [r[0] for r in successful_tasks]
            
            results[concurrent_count] = {
                "total_requests": concurrent_count,
                "successful_requests": len(successful_tasks),
                "failed_requests": len(failed_tasks),
                "success_rate": len(successful_tasks) / concurrent_count * 100,
                "test_duration": test_duration,
                "throughput": concurrent_count / test_duration,
                "avg_response_time": statistics.mean(response_times) if response_times else 0,
                "max_response_time": max(response_times) if response_times else 0,
                "min_response_time": min(response_times) if response_times else 0
            }
            
            print(f"成功率: {results[concurrent_count]['success_rate']:.2f}%")
            print(f"吞吐量: {results[concurrent_count]['throughput']:.2f} req/s")
            print(f"平均响应时间: {results[concurrent_count]['avg_response_time']:.3f}s")
        
        # 验证性能要求
        for concurrent_count, result in results.items():
            # 成功率应该大于95%
            assert result["success_rate"] >= 95.0, f"并发{concurrent_count}时成功率过低: {result['success_rate']:.2f}%"
            
            # 平均响应时间应该小于5秒
            assert result["avg_response_time"] < 5.0, f"并发{concurrent_count}时响应时间过长: {result['avg_response_time']:.3f}s"
            
            # 吞吐量应该随并发数增加
            if concurrent_count <= 50:
                assert result["throughput"] >= concurrent_count * 0.8, f"并发{concurrent_count}时吞吐量过低"

    @pytest.mark.asyncio
    async def test_agent_collaboration_performance(self, agent_pool, performance_metrics):
        """测试智能体协作性能"""
        # 选择测试智能体
        diagnosis_agent = agent_pool["diagnosis_0"]
        knowledge_agent = agent_pool["knowledge_0"]
        execution_agent = agent_pool["execution_0"]
        analysis_agent = agent_pool["analysis_0"]
        
        # 配置Mock服务响应
        knowledge_agent.knowledge_service.search_knowledge.return_value = {
            "results": [{"id": "kb_001", "title": "测试知识", "content": "测试内容"}]
        }
        
        execution_agent.execution_service.execute_diagnostic_command.return_value = {
            "command": "test_command",
            "result": {"success": True, "output": "测试输出"}
        }
        
        analysis_agent.agent_service.get_historical_cases.return_value = {
            "similar_cases": [{"case_id": "case_001", "similarity": 0.85}]
        }
        
        async def collaborative_workflow() -> float:
            """执行协作工作流程"""
            start_time = time.time()
            
            # 1. 诊断
            diagnosis_result = await diagnosis_agent.diagnose_problem(
                "测试网络问题",
                {"test": "data"}
            )
            
            # 2. 知识查询
            knowledge_msg = AgentMessage(
                sender_id="diag_000",
                receiver_id="know_000",
                message_type="knowledge_request",
                content={"query": "测试查询", "context": diagnosis_result}
            )
            knowledge_result = await knowledge_agent.handle_message(knowledge_msg)
            
            # 3. 执行测试
            execution_msg = AgentMessage(
                sender_id="diag_000",
                receiver_id="exec_000",
                message_type="execution_request",
                content={"commands": ["test_cmd"], "context": diagnosis_result}
            )
            execution_result = await execution_agent.handle_message(execution_msg)
            
            # 4. 分析
            analysis_msg = AgentMessage(
                sender_id="diag_000",
                receiver_id="anal_000",
                message_type="analysis_request",
                content={"data": diagnosis_result}
            )
            analysis_result = await analysis_agent.handle_message(analysis_msg)
            
            return time.time() - start_time
        
        # 执行多次协作流程测试
        collaboration_times = []
        for i in range(50):
            duration = await collaborative_workflow()
            collaboration_times.append(duration)
            performance_metrics.record_response_time(duration)
            performance_metrics.record_success()
        
        # 分析协作性能
        avg_time = statistics.mean(collaboration_times)
        max_time = max(collaboration_times)
        min_time = min(collaboration_times)
        p95_time = statistics.quantiles(collaboration_times, n=20)[18]
        
        print(f"\n智能体协作性能统计:")
        print(f"平均时间: {avg_time:.3f}s")
        print(f"最大时间: {max_time:.3f}s")
        print(f"最小时间: {min_time:.3f}s")
        print(f"95%分位: {p95_time:.3f}s")
        
        # 性能要求验证
        assert avg_time < 2.0, f"协作平均时间过长: {avg_time:.3f}s"
        assert p95_time < 3.0, f"协作95%分位时间过长: {p95_time:.3f}s"

    @pytest.mark.asyncio
    async def test_knowledge_search_performance(self, agent_pool, performance_metrics):
        """测试知识搜索性能"""
        knowledge_agents = [agent for name, agent in agent_pool.items() if name.startswith("knowledge_")]
        
        # 准备搜索查询
        search_queries = [
            "网络连接故障",
            "服务器性能问题",
            "安全策略配置",
            "数据备份流程",
            "系统监控告警",
            "负载均衡设置",
            "防火墙规则",
            "DNS解析问题",
            "带宽优化",
            "故障恢复程序"
        ] * 20  # 200个查询
        
        # 配置Mock知识库响应
        for agent in knowledge_agents:
            agent.knowledge_service.search_knowledge.return_value = {
                "results": [
                    {
                        "id": f"kb_{i:03d}",
                        "title": f"知识条目{i}",
                        "content": f"这是知识内容{i}" * 50,  # 模拟较长内容
                        "relevance_score": random.uniform(0.7, 0.99)
                    }
                    for i in range(10)
                ]
            }
        
        async def search_knowledge(agent: KnowledgeAgent, query: str) -> float:
            """执行知识搜索"""
            start_time = time.time()
            try:
                message = AgentMessage(
                    sender_id="test",
                    receiver_id=agent.agent_id,
                    message_type="knowledge_request",
                    content={"query": query, "max_results": 10}
                )
                await agent.handle_message(message)
                return time.time() - start_time
            except Exception:
                return time.time() - start_time
        
        # 执行并发搜索测试
        concurrent_levels = [10, 25, 50, 100]
        search_results = {}
        
        for concurrent_count in concurrent_levels:
            test_queries = search_queries[:concurrent_count]
            
            # 创建并发搜索任务
            tasks = []
            for i, query in enumerate(test_queries):
                agent = knowledge_agents[i % len(knowledge_agents)]
                task = search_knowledge(agent, query)
                tasks.append(task)
            
            # 执行并发搜索
            start_time = time.time()
            search_times = await asyncio.gather(*tasks)
            total_time = time.time() - start_time
            
            search_results[concurrent_count] = {
                "total_searches": concurrent_count,
                "total_time": total_time,
                "avg_search_time": statistics.mean(search_times),
                "max_search_time": max(search_times),
                "searches_per_second": concurrent_count / total_time,
                "p95_search_time": statistics.quantiles(search_times, n=20)[18]
            }
            
            print(f"\n并发搜索 {concurrent_count}:")
            print(f"平均搜索时间: {search_results[concurrent_count]['avg_search_time']:.3f}s")
            print(f"搜索吞吐量: {search_results[concurrent_count]['searches_per_second']:.2f} searches/s")
        
        # 验证搜索性能
        for level, result in search_results.items():
            assert result["avg_search_time"] < 1.0, f"搜索时间过长: {result['avg_search_time']:.3f}s"
            assert result["searches_per_second"] >= level * 0.5, f"搜索吞吐量过低"

    @pytest.mark.asyncio
    async def test_session_management_performance(self, performance_metrics):
        """测试会话管理性能"""
        session_service = AsyncMock(spec=SessionService)
        
        # Mock会话操作
        session_service.create_session.return_value = "sess_001"
        session_service.update_context.return_value = {"status": "success"}
        session_service.get_session.return_value = {
            "session_id": "sess_001",
            "status": "active",
            "context": {"test": "data"}
        }
        
        async def session_operations() -> float:
            """执行会话操作"""
            start_time = time.time()
            
            # 创建会话
            session_id = await session_service.create_session({
                "user_id": "user_001",
                "problem": "测试问题"
            })
            
            # 更新上下文
            for i in range(5):
                await session_service.update_context(session_id, {
                    f"step_{i}": f"data_{i}",
                    "timestamp": datetime.now().isoformat()
                })
            
            # 查询会话
            await session_service.get_session(session_id)
            
            return time.time() - start_time
        
        # 执行会话管理压力测试
        concurrent_sessions = [10, 25, 50, 100]
        session_results = {}
        
        for session_count in concurrent_sessions:
            tasks = [session_operations() for _ in range(session_count)]
            
            start_time = time.time()
            operation_times = await asyncio.gather(*tasks)
            total_time = time.time() - start_time
            
            session_results[session_count] = {
                "concurrent_sessions": session_count,
                "total_time": total_time,
                "avg_operation_time": statistics.mean(operation_times),
                "sessions_per_second": session_count / total_time
            }
            
            print(f"\n并发会话 {session_count}:")
            print(f"平均操作时间: {session_results[session_count]['avg_operation_time']:.3f}s")
            print(f"会话处理速度: {session_results[session_count]['sessions_per_second']:.2f} sessions/s")
        
        # 验证会话管理性能
        for level, result in session_results.items():
            assert result["avg_operation_time"] < 3.0, f"会话操作时间过长: {result['avg_operation_time']:.3f}s"

    @pytest.mark.asyncio
    async def test_memory_and_resource_usage(self, agent_pool):
        """测试内存和资源使用情况"""
        import psutil
        import gc
        
        # 记录初始内存使用
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 执行大量操作
        operations_count = 1000
        diagnosis_agent = agent_pool["diagnosis_0"]
        
        memory_samples = []
        
        for i in range(operations_count):
            # 执行诊断操作
            await diagnosis_agent.diagnose_problem(
                f"内存测试问题 {i}",
                {"large_data": "x" * 1000}  # 模拟较大数据
            )
            
            # 每100次操作记录内存使用
            if i % 100 == 0:
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_samples.append(current_memory)
                
                # 强制垃圾回收
                gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = final_memory - initial_memory
        
        print(f"\n内存使用分析:")
        print(f"初始内存: {initial_memory:.2f} MB")
        print(f"最终内存: {final_memory:.2f} MB")
        print(f"内存增长: {memory_increase:.2f} MB")
        print(f"平均每操作内存增长: {memory_increase/operations_count:.4f} MB")
        
        # 验证内存使用合理性
        assert memory_increase < 100, f"内存增长过多: {memory_increase:.2f} MB"
        assert memory_increase / operations_count < 0.1, "单操作内存增长过多"

    @pytest.mark.asyncio
    async def test_error_recovery_performance(self, agent_pool, performance_metrics):
        """测试错误恢复性能"""
        diagnosis_agent = agent_pool["diagnosis_0"]
        
        # 配置间歇性失败
        call_count = 0
        def mock_diagnose_with_failures(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 5 == 0:  # 每5次调用失败一次
                raise Exception("模拟服务故障")
            return {"diagnosis_id": f"diag_{call_count}", "status": "completed"}
        
        diagnosis_agent.diagnose_problem = AsyncMock(side_effect=mock_diagnose_with_failures)
        
        async def diagnose_with_retry(problem_id: int) -> Tuple[float, bool]:
            """带重试的诊断"""
            start_time = time.time()
            max_retries = 3
            
            for attempt in range(max_retries):
                try:
                    await diagnosis_agent.diagnose_problem(
                        f"重试测试问题 {problem_id}",
                        {"attempt": attempt}
                    )
                    return time.time() - start_time, True
                except Exception:
                    if attempt == max_retries - 1:
                        return time.time() - start_time, False
                    await asyncio.sleep(0.1 * (attempt + 1))  # 指数退避
            
            return time.time() - start_time, False
        
        # 执行错误恢复测试
        test_count = 100
        tasks = [diagnose_with_retry(i) for i in range(test_count)]
        results = await asyncio.gather(*tasks)
        
        # 分析恢复性能
        successful_results = [r for r in results if r[1]]
        failed_results = [r for r in results if not r[1]]
        
        success_rate = len(successful_results) / test_count * 100
        avg_success_time = statistics.mean([r[0] for r in successful_results]) if successful_results else 0
        
        print(f"\n错误恢复性能:")
        print(f"成功率: {success_rate:.2f}%")
        print(f"平均成功时间: {avg_success_time:.3f}s")
        print(f"失败次数: {len(failed_results)}")
        
        # 验证错误恢复效果
        assert success_rate >= 80.0, f"错误恢复成功率过低: {success_rate:.2f}%"
        assert avg_success_time < 1.0, f"错误恢复时间过长: {avg_success_time:.3f}s"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])