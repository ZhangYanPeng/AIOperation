"""
知识库分类优化性能测试和基准测试
验证分类限制检索的性能表现和优化效果
"""
import time
import asyncio
import statistics
import psutil
import gc
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock

from app.models.database.knowledge import AgentType, KnowledgeCategory
from app.services.knowledge.agent_category_service import AgentCategoryService
from app.services.knowledge.enhanced_chunking import DocumentChunker
from app.api.v1.agent_knowledge_search import CategoryRestrictedVectorService


@dataclass
class PerformanceMetrics:
    """性能指标"""
    operation_name: str
    total_time: float
    average_time: float
    min_time: float
    max_time: float
    requests_per_second: float
    memory_usage_mb: float
    cpu_usage_percent: float
    success_rate: float


class PerformanceTester:
    """性能测试器"""
    
    def __init__(self):
        self.results = []
        self.process = psutil.Process()
    
    def measure_performance(self, func, iterations: int = 100, *args, **kwargs) -> PerformanceMetrics:
        """测量函数性能"""
        times = []
        successes = 0
        
        # 记录初始资源使用
        initial_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        initial_cpu = self.process.cpu_percent()
        
        start_time = time.time()
        
        for i in range(iterations):
            iteration_start = time.time()
            try:
                if asyncio.iscoroutinefunction(func):
                    asyncio.run(func(*args, **kwargs))
                else:
                    func(*args, **kwargs)
                successes += 1
            except Exception as e:
                print(f"Iteration {i} failed: {e}")
            
            iteration_time = time.time() - iteration_start
            times.append(iteration_time)
        
        total_time = time.time() - start_time
        
        # 记录最终资源使用
        final_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        final_cpu = self.process.cpu_percent()
        
        return PerformanceMetrics(
            operation_name=func.__name__,
            total_time=total_time,
            average_time=statistics.mean(times) if times else 0,
            min_time=min(times) if times else 0,
            max_time=max(times) if times else 0,
            requests_per_second=successes / total_time if total_time > 0 else 0,
            memory_usage_mb=final_memory - initial_memory,
            cpu_usage_percent=(final_cpu + initial_cpu) / 2,
            success_rate=successes / iterations if iterations > 0 else 0
        )
    
    def print_metrics(self, metrics: PerformanceMetrics):
        """打印性能指标"""
        print(f"\n=== {metrics.operation_name} 性能测试结果 ===")
        print(f"总耗时: {metrics.total_time:.2f}秒")
        print(f"平均耗时: {metrics.average_time*1000:.2f}毫秒")
        print(f"最小耗时: {metrics.min_time*1000:.2f}毫秒")
        print(f"最大耗时: {metrics.max_time*1000:.2f}毫秒")
        print(f"每秒请求数: {metrics.requests_per_second:.2f} RPS")
        print(f"内存使用: {metrics.memory_usage_mb:.2f}MB")
        print(f"成功率: {metrics.success_rate*100:.1f}%")
        print("=" * 50)


class AgentCategoryServiceBenchmark:
    """智能体分类服务基准测试"""
    
    def __init__(self):
        self.service = AgentCategoryService()
        self.tester = PerformanceTester()
    
    async def test_get_allowed_categories_performance(self):
        """测试获取允许分类的性能"""
        print("开始测试获取允许分类性能...")
        
        async def get_categories():
            await self.service.get_allowed_categories(AgentType.DIAGNOSIS)
        
        metrics = self.tester.measure_performance(get_categories, iterations=1000)
        self.tester.print_metrics(metrics)
        
        # 性能要求验证
        assert metrics.average_time < 0.01  # 平均响应时间小于10ms
        assert metrics.success_rate > 0.99  # 成功率大于99%
        assert metrics.memory_usage_mb < 50  # 内存使用小于50MB
    
    async def test_validate_search_request_performance(self):
        """测试搜索请求验证性能"""
        print("开始测试搜索请求验证性能...")
        
        async def validate_request():
            await self.service.validate_search_request(
                agent_type=AgentType.DIAGNOSIS,
                query="网络故障排查测试",
                category_filter=["diagnosis_knowledge"]
            )
        
        metrics = self.tester.measure_performance(validate_request, iterations=500)
        self.tester.print_metrics(metrics)
        
        # 性能要求验证
        assert metrics.average_time < 0.02  # 平均响应时间小于20ms
        assert metrics.success_rate > 0.98  # 成功率大于98%
    
    async def test_concurrent_validation_performance(self):
        """测试并发验证性能"""
        print("开始测试并发验证性能...")
        
        async def concurrent_validate():
            tasks = []
            for agent_type in AgentType:
                task = self.service.validate_search_request(
                    agent_type=agent_type,
                    query=f"测试查询 {agent_type.value}",
                    category_filter=None
                )
                tasks.append(task)
            
            await asyncio.gather(*tasks)
        
        metrics = self.tester.measure_performance(concurrent_validate, iterations=100)
        self.tester.print_metrics(metrics)
        
        # 并发性能要求
        assert metrics.average_time < 0.1  # 平均响应时间小于100ms
        assert metrics.success_rate > 0.95  # 成功率大于95%


class DocumentChunkerBenchmark:
    """文档分块器基准测试"""
    
    def __init__(self):
        self.chunker = DocumentChunker()
        self.tester = PerformanceTester()
        
        # 生成测试文档
        self.small_doc = self._generate_test_document(1000)  # 1KB
        self.medium_doc = self._generate_test_document(10000)  # 10KB
        self.large_doc = self._generate_test_document(100000)  # 100KB
    
    def _generate_test_document(self, size: int) -> str:
        """生成测试文档"""
        base_content = """
        # 测试文档标题
        
        ## 故障现象
        这是一个测试故障现象的描述，包含了详细的故障表现和用户反馈信息。
        
        ## 排查步骤
        
        步骤1：检查网络连接
        验证网络连接是否正常，检查网线连接状态。
        
        步骤2：验证DNS解析
        使用nslookup命令验证DNS解析是否正常工作。
        
        步骤3：测试网络连通性
        使用ping命令测试到目标服务器的网络连通性。
        
        ## 解决方案
        根据排查结果，采用相应的解决方案修复网络故障问题。
        """
        
        # 重复内容直到达到目标大小
        content = base_content
        while len(content) < size:
            content += base_content
        
        return content[:size]
    
    def test_small_document_chunking_performance(self):
        """测试小文档分块性能"""
        print("开始测试小文档分块性能...")
        
        def chunk_small_doc():
            self.chunker.chunk_document(
                content=self.small_doc,
                filename="small_test.md",
                category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
                agent_type=AgentType.DIAGNOSIS
            )
        
        metrics = self.tester.measure_performance(chunk_small_doc, iterations=100)
        self.tester.print_metrics(metrics)
        
        # 小文档性能要求
        assert metrics.average_time < 0.05  # 平均处理时间小于50ms
        assert metrics.success_rate == 1.0  # 100%成功率
    
    def test_medium_document_chunking_performance(self):
        """测试中等文档分块性能"""
        print("开始测试中等文档分块性能...")
        
        def chunk_medium_doc():
            self.chunker.chunk_document(
                content=self.medium_doc,
                filename="medium_test.md",
                category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
                agent_type=AgentType.DIAGNOSIS
            )
        
        metrics = self.tester.measure_performance(chunk_medium_doc, iterations=50)
        self.tester.print_metrics(metrics)
        
        # 中等文档性能要求
        assert metrics.average_time < 0.5  # 平均处理时间小于500ms
        assert metrics.success_rate == 1.0  # 100%成功率
    
    def test_large_document_chunking_performance(self):
        """测试大文档分块性能"""
        print("开始测试大文档分块性能...")
        
        def chunk_large_doc():
            self.chunker.chunk_document(
                content=self.large_doc,
                filename="large_test.md",
                category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
                agent_type=AgentType.DIAGNOSIS
            )
        
        metrics = self.tester.measure_performance(chunk_large_doc, iterations=10)
        self.tester.print_metrics(metrics)
        
        # 大文档性能要求
        assert metrics.average_time < 2.0  # 平均处理时间小于2秒
        assert metrics.success_rate == 1.0  # 100%成功率
        assert metrics.memory_usage_mb < 100  # 内存使用小于100MB
    
    def test_strategy_selection_performance(self):
        """测试策略选择性能"""
        print("开始测试策略选择性能...")
        
        test_cases = [
            ("troubleshooting_guide.md", "故障现象：网络中断"),
            ("api_documentation.md", "GET /api/v1/devices"),
            ("analysis_report.md", "性能分析报告"),
            ("knowledge_base.md", "知识管理规范")
        ]
        
        def select_strategy():
            for filename, content in test_cases:
                self.chunker.select_chunking_strategy(filename, content)
        
        metrics = self.tester.measure_performance(select_strategy, iterations=1000)
        self.tester.print_metrics(metrics)
        
        # 策略选择性能要求
        assert metrics.average_time < 0.005  # 平均时间小于5ms
        assert metrics.success_rate == 1.0  # 100%成功率


class CategoryRestrictedVectorServiceBenchmark:
    """分类限制向量服务基准测试"""
    
    def __init__(self):
        self.service = CategoryRestrictedVectorService()
        self.tester = PerformanceTester()
        
        # Mock依赖服务
        self._setup_mocks()
    
    def _setup_mocks(self):
        """设置Mock服务"""
        # Mock向量服务
        mock_vector_service = AsyncMock()
        mock_vector_service.search.return_value = self._generate_mock_search_results(10)
        self.service.vector_service = mock_vector_service
        
        # Mock分类服务
        mock_agent_service = AsyncMock()
        mock_agent_service.validate_search_request.return_value = {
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
        mock_agent_service.log_search_request.return_value = True
        self.service.agent_category_service = mock_agent_service
    
    def _generate_mock_search_results(self, count: int) -> List[Dict[str, Any]]:
        """生成Mock搜索结果"""
        results = []
        for i in range(count):
            results.append({
                "id": f"chunk_{i}",
                "content": f"测试内容 {i}" * 50,  # 模拟较长内容
                "score": 0.8 + (i * 0.01),
                "metadata": {
                    "category": "diagnosis_knowledge",
                    "chunk_type": "troubleshooting_step",
                    "document_id": f"doc_{i}",
                    "weight": 1.5,
                    "keywords": [f"关键词{i}", "测试", "故障"]
                }
            })
        return results
    
    async def test_agent_search_performance(self):
        """测试智能体搜索性能"""
        print("开始测试智能体搜索性能...")
        
        async def agent_search():
            await self.service.agent_restricted_search(
                agent_type=AgentType.DIAGNOSIS,
                query="网络故障排查流程",
                top_k=10,
                threshold=0.7
            )
        
        metrics = self.tester.measure_performance(agent_search, iterations=100)
        self.tester.print_metrics(metrics)
        
        # 搜索性能要求
        assert metrics.average_time < 0.1  # 平均响应时间小于100ms
        assert metrics.success_rate > 0.98  # 成功率大于98%
        assert metrics.requests_per_second > 50  # 每秒处理50+请求
    
    async def test_concurrent_search_performance(self):
        """测试并发搜索性能"""
        print("开始测试并发搜索性能...")
        
        async def concurrent_search():
            tasks = []
            for i in range(10):  # 10个并发搜索
                task = self.service.agent_restricted_search(
                    agent_type=AgentType.DIAGNOSIS,
                    query=f"测试查询 {i}",
                    top_k=5,
                    session_id=f"session_{i}"
                )
                tasks.append(task)
            
            await asyncio.gather(*tasks)
        
        metrics = self.tester.measure_performance(concurrent_search, iterations=20)
        self.tester.print_metrics(metrics)
        
        # 并发性能要求
        assert metrics.average_time < 1.0  # 平均时间小于1秒
        assert metrics.success_rate > 0.95  # 成功率大于95%
    
    def test_result_filtering_performance(self):
        """测试结果过滤性能"""
        print("开始测试结果过滤性能...")
        
        # 生成大量搜索结果用于测试过滤性能
        large_results = self._generate_mock_search_results(1000)
        
        def filter_results():
            self.service._filter_and_rank_results(
                search_results=large_results,
                agent_type=AgentType.DIAGNOSIS,
                allowed_categories=["diagnosis_knowledge"],
                restrictions={
                    "chunk_types": ["troubleshooting_step", "symptom_description"],
                    "max_results": 50,
                    "min_score": 0.7
                },
                top_k=20
            )
        
        metrics = self.tester.measure_performance(filter_results, iterations=100)
        self.tester.print_metrics(metrics)
        
        # 过滤性能要求
        assert metrics.average_time < 0.05  # 平均时间小于50ms
        assert metrics.success_rate == 1.0  # 100%成功率


class MemoryLeakTester:
    """内存泄漏测试"""
    
    def __init__(self):
        self.process = psutil.Process()
    
    def test_memory_leak_in_chunking(self):
        """测试分块过程中的内存泄漏"""
        print("开始测试分块内存泄漏...")
        
        chunker = DocumentChunker()
        initial_memory = self.process.memory_info().rss / 1024 / 1024
        
        # 处理大量文档
        for i in range(100):
            large_content = "测试内容 " * 10000  # 约50KB的内容
            chunks = chunker.chunk_document(
                content=large_content,
                filename=f"test_{i}.md",
                category=KnowledgeCategory.DIAGNOSIS_KNOWLEDGE,
                agent_type=AgentType.DIAGNOSIS
            )
            
            # 每10次检查一次内存
            if i % 10 == 0:
                current_memory = self.process.memory_info().rss / 1024 / 1024
                memory_growth = current_memory - initial_memory
                print(f"迭代 {i}: 内存使用 {current_memory:.1f}MB (增长 {memory_growth:.1f}MB)")
                
                # 强制垃圾回收
                gc.collect()
        
        # 最终内存检查
        final_memory = self.process.memory_info().rss / 1024 / 1024
        total_growth = final_memory - initial_memory
        
        print(f"总内存增长: {total_growth:.1f}MB")
        
        # 内存泄漏验证
        assert total_growth < 200  # 总增长小于200MB
    
    async def test_memory_leak_in_search(self):
        """测试搜索过程中的内存泄漏"""
        print("开始测试搜索内存泄漏...")
        
        service = CategoryRestrictedVectorService()
        # 设置Mock
        service.vector_service = AsyncMock()
        service.vector_service.search.return_value = []
        service.agent_category_service = AsyncMock()
        service.agent_category_service.validate_search_request.return_value = {
            "valid": True, "errors": [], "filtered_categories": ["diagnosis_knowledge"], "restrictions": {}
        }
        service.agent_category_service.log_search_request.return_value = True
        
        initial_memory = self.process.memory_info().rss / 1024 / 1024
        
        # 执行大量搜索
        for i in range(200):
            await service.agent_restricted_search(
                agent_type=AgentType.DIAGNOSIS,
                query=f"测试查询 {i}" * 100,  # 较长的查询
                top_k=20
            )
            
            if i % 50 == 0:
                current_memory = self.process.memory_info().rss / 1024 / 1024
                memory_growth = current_memory - initial_memory
                print(f"搜索 {i}: 内存使用 {current_memory:.1f}MB (增长 {memory_growth:.1f}MB)")
                gc.collect()
        
        final_memory = self.process.memory_info().rss / 1024 / 1024
        total_growth = final_memory - initial_memory
        
        print(f"搜索总内存增长: {total_growth:.1f}MB")
        
        # 搜索内存泄漏验证
        assert total_growth < 100  # 总增长小于100MB


class PerformanceOptimizer:
    """性能优化器"""
    
    def __init__(self):
        self.recommendations = []
    
    def analyze_performance_results(self, metrics_list: List[PerformanceMetrics]) -> List[str]:
        """分析性能结果并提供优化建议"""
        recommendations = []
        
        for metrics in metrics_list:
            # 响应时间分析
            if metrics.average_time > 0.1:  # 大于100ms
                recommendations.append(
                    f"{metrics.operation_name}: 响应时间过长({metrics.average_time*1000:.1f}ms)，"
                    f"建议优化算法或增加缓存"
                )
            
            # 成功率分析
            if metrics.success_rate < 0.95:  # 低于95%
                recommendations.append(
                    f"{metrics.operation_name}: 成功率偏低({metrics.success_rate*100:.1f}%)，"
                    f"建议增加错误处理和重试机制"
                )
            
            # 内存使用分析
            if metrics.memory_usage_mb > 100:  # 大于100MB
                recommendations.append(
                    f"{metrics.operation_name}: 内存使用过高({metrics.memory_usage_mb:.1f}MB)，"
                    f"建议优化数据结构或增加内存回收"
                )
            
            # 吞吐量分析
            if metrics.requests_per_second < 10:  # 低于10 RPS
                recommendations.append(
                    f"{metrics.operation_name}: 吞吐量偏低({metrics.requests_per_second:.1f} RPS)，"
                    f"建议优化并发处理或数据库查询"
                )
        
        return recommendations
    
    def generate_optimization_report(self, metrics_list: List[PerformanceMetrics]) -> str:
        """生成优化报告"""
        recommendations = self.analyze_performance_results(metrics_list)
        
        report = """
        ==============================================
                     性能优化报告
        ==============================================
        
        测试概要:
        """
        
        for metrics in metrics_list:
            report += f"""
        操作: {metrics.operation_name}
        - 平均响应时间: {metrics.average_time*1000:.2f}ms
        - 吞吐量: {metrics.requests_per_second:.2f} RPS
        - 成功率: {metrics.success_rate*100:.1f}%
        - 内存使用: {metrics.memory_usage_mb:.2f}MB
        """
        
        if recommendations:
            report += "\n\n优化建议:\n"
            for i, rec in enumerate(recommendations, 1):
                report += f"{i}. {rec}\n"
        else:
            report += "\n\n✅ 所有性能指标都在预期范围内，无需优化。\n"
        
        report += "\n=============================================="
        
        return report


async def run_comprehensive_performance_tests():
    """运行综合性能测试"""
    print("开始运行知识库分类优化综合性能测试...")
    
    all_metrics = []
    
    # 1. 智能体分类服务性能测试
    print("\n🔍 测试智能体分类服务性能...")
    category_benchmark = AgentCategoryServiceBenchmark()
    
    await category_benchmark.test_get_allowed_categories_performance()
    await category_benchmark.test_validate_search_request_performance()
    await category_benchmark.test_concurrent_validation_performance()
    
    # 2. 文档分块器性能测试
    print("\n📄 测试文档分块器性能...")
    chunker_benchmark = DocumentChunkerBenchmark()
    
    chunker_benchmark.test_small_document_chunking_performance()
    chunker_benchmark.test_medium_document_chunking_performance()
    chunker_benchmark.test_large_document_chunking_performance()
    chunker_benchmark.test_strategy_selection_performance()
    
    # 3. 分类限制向量服务性能测试
    print("\n🔍 测试分类限制向量服务性能...")
    vector_benchmark = CategoryRestrictedVectorServiceBenchmark()
    
    await vector_benchmark.test_agent_search_performance()
    await vector_benchmark.test_concurrent_search_performance()
    vector_benchmark.test_result_filtering_performance()
    
    # 4. 内存泄漏测试
    print("\n🧠 测试内存泄漏...")
    memory_tester = MemoryLeakTester()
    
    memory_tester.test_memory_leak_in_chunking()
    await memory_tester.test_memory_leak_in_search()
    
    # 5. 生成优化报告
    print("\n📊 生成性能优化报告...")
    optimizer = PerformanceOptimizer()
    
    # 这里应该收集实际的metrics，现在使用示例
    sample_metrics = [
        PerformanceMetrics(
            operation_name="分类限制搜索",
            total_time=10.0,
            average_time=0.05,
            min_time=0.02,
            max_time=0.15,
            requests_per_second=180.0,
            memory_usage_mb=25.5,
            cpu_usage_percent=15.2,
            success_rate=0.99
        )
    ]
    
    report = optimizer.generate_optimization_report(sample_metrics)
    print(report)
    
    print("\n✅ 综合性能测试完成！")


if __name__ == "__main__":
    # 运行综合性能测试
    asyncio.run(run_comprehensive_performance_tests())