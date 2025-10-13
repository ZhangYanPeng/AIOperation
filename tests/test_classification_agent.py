"""
分类智能体测试
测试问题分类的准确性和性能
"""
import pytest
import asyncio
from typing import Dict, Any
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from agents.classification_agent import ClassificationAgent, IntentAnalysisModule


class TestIntentAnalysisModule:
    """意图分析模块测试"""
    
    @pytest.fixture
    def intent_analyzer(self):
        """创建意图分析器"""
        return IntentAnalysisModule()
    
    @pytest.mark.asyncio
    async def test_website_access_classification(self, intent_analyzer):
        """测试网站访问故障分类"""
        test_cases = [
            {
                "description": "www.google.com打不开",
                "expected_type": "website_access",
                "expected_domain": "www.google.com",
                "min_confidence": 0.9
            },
            {
                "description": "访问百度很慢",
                "expected_type": "website_access",
                "expected_domain": "baidu.com",
                "min_confidence": 0.9
            },
            {
                "description": "无法访问https://www.taobao.com",
                "expected_type": "website_access",
                "expected_domain": "www.taobao.com",
                "min_confidence": 0.95
            },
            {
                "description": "知乎打不开了",
                "expected_type": "website_access",
                "expected_domain": "zhihu.com",
                "min_confidence": 0.9
            },
            {
                "description": "example.com加载失败",
                "expected_type": "website_access",
                "expected_domain": "example.com",
                "min_confidence": 0.9
            }
        ]
        
        for case in test_cases:
            result = await intent_analyzer.analyze_intent(case["description"])
            
            # 验证诊断类型
            assert result.diagnosis_type == case["expected_type"], \
                f"分类错误: {case['description']} -> {result.diagnosis_type} (期望: {case['expected_type']})"
            
            # 验证域名提取
            assert "domain" in result.parameters, \
                f"未提取到域名: {case['description']}"
            assert result.parameters["domain"] == case["expected_domain"], \
                f"域名提取错误: {result.parameters['domain']} (期望: {case['expected_domain']})"
            
            # 验证置信度
            assert result.confidence >= case["min_confidence"], \
                f"置信度过低: {result.confidence} < {case['min_confidence']}"
            
            print(f"✅ {case['description']} -> {result.diagnosis_type} (domain: {result.parameters['domain']}, confidence: {result.confidence})")
    
    @pytest.mark.asyncio
    async def test_network_connectivity_classification(self, intent_analyzer):
        """测试网络连通性分类"""
        test_cases = [
            {
                "description": "ping 8.8.8.8超时",
                "expected_type": "network_connectivity",
                "expected_target": "8.8.8.8",
                "min_confidence": 0.85
            },
            {
                "description": "无法连接192.168.1.1",
                "expected_type": "network_connectivity",
                "expected_target": "192.168.1.1",
                "min_confidence": 0.85
            },
            {
                "description": "测试到10.0.0.100的连通性",
                "expected_type": "network_connectivity",
                "expected_target": "10.0.0.100",
                "min_confidence": 0.85
            }
        ]
        
        for case in test_cases:
            result = await intent_analyzer.analyze_intent(case["description"])
            
            assert result.diagnosis_type == case["expected_type"], \
                f"分类错误: {case['description']} -> {result.diagnosis_type}"
            
            assert "target" in result.parameters, \
                f"未提取到目标IP: {case['description']}"
            assert result.parameters["target"] == case["expected_target"], \
                f"IP提取错误: {result.parameters['target']} (期望: {case['expected_target']})"
            
            assert result.confidence >= case["min_confidence"], \
                f"置信度过低: {result.confidence} < {case['min_confidence']}"
            
            print(f"✅ {case['description']} -> {result.diagnosis_type} (target: {result.parameters['target']}, confidence: {result.confidence})")
    
    @pytest.mark.asyncio
    async def test_service_health_classification(self, intent_analyzer):
        """测试服务健康检查分类"""
        test_cases = [
            {
                "description": "MySQL服务连不上",
                "expected_type": "service_health",
                "expected_service": "mysql"
            },
            {
                "description": "80端口无法访问",
                "expected_type": "service_health",
                "expected_port": 80
            },
            {
                "description": "检查SSH服务状态",
                "expected_type": "service_health",
                "expected_service": "ssh"
            },
            {
                "description": "3306端口是否开放",
                "expected_type": "service_health",
                "expected_port": 3306
            }
        ]
        
        for case in test_cases:
            result = await intent_analyzer.analyze_intent(case["description"])
            
            assert result.diagnosis_type == case["expected_type"], \
                f"分类错误: {case['description']} -> {result.diagnosis_type}"
            
            if "expected_service" in case:
                assert "service_name" in result.parameters, \
                    f"未提取到服务名: {case['description']}"
                assert result.parameters["service_name"] == case["expected_service"], \
                    f"服务名提取错误: {result.parameters['service_name']}"
            
            if "expected_port" in case:
                assert "port" in result.parameters, \
                    f"未提取到端口: {case['description']}"
                assert result.parameters["port"] == case["expected_port"], \
                    f"端口提取错误: {result.parameters['port']}"
            
            print(f"✅ {case['description']} -> {result.diagnosis_type} (params: {result.parameters})")
    
    @pytest.mark.asyncio
    async def test_general_diagnosis_classification(self, intent_analyzer):
        """测试通用诊断分类"""
        test_cases = [
            "网络有问题",
            "系统不正常",
            "帮我诊断一下",
            "出故障了"
        ]
        
        for description in test_cases:
            result = await intent_analyzer.analyze_intent(description)
            
            assert result.diagnosis_type == "general_diagnosis", \
                f"分类错误: {description} -> {result.diagnosis_type} (期望: general_diagnosis)"
            
            assert result.confidence < 0.7, \
                f"置信度应该较低: {result.confidence}"
            
            print(f"✅ {description} -> {result.diagnosis_type} (confidence: {result.confidence})")
    
    @pytest.mark.asyncio
    async def test_domain_extraction(self, intent_analyzer):
        """测试域名提取"""
        test_cases = [
            ("www.example.com", "www.example.com"),
            ("example.com", "example.com"),
            ("https://www.google.com/search", "www.google.com"),
            ("http://baidu.com", "baidu.com"),
            ("百度", "baidu.com"),
            ("淘宝网", "taobao.com"),
            ("知乎", "zhihu.com")
        ]
        
        for input_text, expected_domain in test_cases:
            domain = intent_analyzer._extract_domain(input_text)
            assert domain == expected_domain, \
                f"域名提取错误: '{input_text}' -> {domain} (期望: {expected_domain})"
            print(f"✅ '{input_text}' -> '{domain}'")
    
    @pytest.mark.asyncio
    async def test_ip_extraction(self, intent_analyzer):
        """测试IP地址提取"""
        test_cases = [
            ("ping 8.8.8.8", "8.8.8.8"),
            ("192.168.1.1", "192.168.1.1"),
            ("连接到10.0.0.100", "10.0.0.100"),
            ("172.16.0.1不通", "172.16.0.1")
        ]
        
        for input_text, expected_ip in test_cases:
            ip = intent_analyzer._extract_ip_address(input_text)
            assert ip == expected_ip, \
                f"IP提取错误: '{input_text}' -> {ip} (期望: {expected_ip})"
            print(f"✅ '{input_text}' -> '{ip}'")
    
    @pytest.mark.asyncio
    async def test_service_extraction(self, intent_analyzer):
        """测试服务信息提取"""
        test_cases = [
            {
                "text": "MySQL服务",
                "expected": {"service_name": "mysql"}
            },
            {
                "text": "80端口",
                "expected": {"port": 80}
            },
            {
                "text": "SSH服务的22端口",
                "expected": {"service_name": "ssh", "port": 22}
            },
            {
                "text": "3306端口的MySQL",
                "expected": {"service_name": "mysql", "port": 3306}
            }
        ]
        
        for case in test_cases:
            service_info = intent_analyzer._extract_service_info(case["text"])
            
            assert service_info is not None, \
                f"未提取到服务信息: {case['text']}"
            
            for key, value in case["expected"].items():
                assert key in service_info, \
                    f"缺少字段 {key}: {case['text']}"
                assert service_info[key] == value, \
                    f"字段值错误: {key}={service_info[key]} (期望: {value})"
            
            print(f"✅ '{case['text']}' -> {service_info}")


class TestClassificationAgent:
    """分类智能体测试"""
    
    @pytest.fixture
    async def agent(self):
        """创建分类智能体"""
        agent = ClassificationAgent()
        yield agent
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, agent):
        """测试智能体初始化"""
        assert agent.agent_id == "classification_agent"
        assert agent.name == "问题分类智能体"
        assert agent.intent_analyzer is not None
        print("✅ 分类智能体初始化成功")
    
    @pytest.mark.asyncio
    async def test_process_message(self, agent):
        """测试消息处理"""
        from agents.base_agent import AgentMessage
        import time
        
        message = AgentMessage(
            id="test_msg_001",
            sender="test_user",
            receiver="classification_agent",
            content="www.baidu.com打不开",
            message_type="classification_request",
            metadata={},
            timestamp=time.time()
        )
        
        response = await agent.process_message(message)
        
        assert response is not None
        assert response.message_type == "classification_response"
        assert "classification_result" in response.metadata
        
        result = response.metadata["classification_result"]
        assert result["diagnosis_type"] == "website_access"
        assert result["parameters"]["domain"] == "baidu.com"
        
        print(f"✅ 消息处理成功: {result}")
    
    @pytest.mark.asyncio
    async def test_routing_generation(self, agent):
        """测试路由生成"""
        from agents.classification_agent import ClassificationResult
        
        classification_result = ClassificationResult(
            diagnosis_type="website_access",
            target_category="DIAGNOSIS_KNOWLEDGE",
            parameters={"domain": "www.example.com"},
            confidence=0.95,
            reasoning="测试用例",
            suggested_agent="diagnosis_agent"
        )
        
        routing_info = agent.route_to_knowledge_base(classification_result)
        
        assert routing_info.target_agent == "diagnosis_agent"
        assert routing_info.knowledge_category == "DIAGNOSIS_KNOWLEDGE"
        assert routing_info.search_parameters == {"domain": "www.example.com"}
        assert routing_info.routing_priority == 1
        
        print(f"✅ 路由生成成功: {routing_info}")


@pytest.mark.asyncio
async def test_full_classification_workflow():
    """测试完整分类流程"""
    print("\n" + "=" * 60)
    print("完整分类流程测试")
    print("=" * 60)
    
    agent = ClassificationAgent()
    
    test_problems = [
        "www.google.com打不开",
        "ping 8.8.8.8超时",
        "MySQL服务连接失败",
        "网络有问题"
    ]
    
    for problem in test_problems:
        result = await agent.intent_analyzer.analyze_intent(problem)
        routing = agent.route_to_knowledge_base(result)
        
        print(f"\n问题: {problem}")
        print(f"  诊断类型: {result.diagnosis_type}")
        print(f"  参数: {result.parameters}")
        print(f"  置信度: {result.confidence}")
        print(f"  目标智能体: {routing.target_agent}")
        print(f"  知识库分类: {routing.knowledge_category}")
    
    print("\n" + "=" * 60)
    print("✅ 完整流程测试通过")
    print("=" * 60)


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "-s"])
