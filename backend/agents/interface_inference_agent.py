"""
接口推理智能体 - 文本到接口转换核心组件

本模块实现从人类友好的文本建议到具体HTTP接口调用的智能转换。
"""

import re
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OperationType(Enum):
    """操作类型枚举"""
    DNS_RESOLVE = "dns_resolve"
    CONNECTIVITY_TEST = "connectivity_test"
    PORT_SCAN = "port_scan"
    HTTP_CHECK = "http_check"
    DEVICE_STATUS = "device_status"
    PORT_STATUS = "port_status"
    IP_MANAGEMENT = "ip_management"
    ROUTE_TRACE = "route_trace"
    PROCESS_CHECK = "process_check"
    RESOURCE_CHECK = "resource_check"


@dataclass
class KeywordRule:
    """关键词识别规则"""
    keywords: List[str]
    operation_type: OperationType
    weight: float
    context_hints: List[str] = None


@dataclass
class ParameterRule:
    """参数生成规则"""
    param_name: str
    source_type: str  # user_input, context, previous_result, default, inferred
    extraction_pattern: str = None
    default_value: Any = None
    required: bool = True


@dataclass
class InterfaceMapping:
    """接口映射定义"""
    operation_type: OperationType
    api_endpoint: str
    http_method: str
    parameter_rules: List[ParameterRule]
    response_extractors: Dict[str, str] = None


class TextAnalyzer:
    """文本分析器 - 从文本中提取关键信息"""
    
    def __init__(self):
        self.keyword_rules = self._initialize_keyword_rules()
    
    def _initialize_keyword_rules(self) -> List[KeywordRule]:
        """初始化关键词识别规则"""
        return [
            # DNS解析相关
            KeywordRule(
                keywords=["DNS", "域名", "解析", "查询", "domain"],
                operation_type=OperationType.DNS_RESOLVE,
                weight=0.95,
                context_hints=["IP地址", "域名解析", "DNS服务器"]
            ),
            
            # 连通性测试相关
            KeywordRule(
                keywords=["ping", "连通", "网络", "通信", "connectivity"],
                operation_type=OperationType.CONNECTIVITY_TEST,
                weight=0.90,
                context_hints=["丢包率", "延迟", "网络质量"]
            ),
            
            # 端口相关
            KeywordRule(
                keywords=["端口", "port", "服务", "监听", "开放"],
                operation_type=OperationType.PORT_SCAN,
                weight=0.85,
                context_hints=["端口扫描", "服务检查", "端口状态"]
            ),
            
            # HTTP检查相关
            KeywordRule(
                keywords=["HTTP", "网站", "Web", "页面", "服务器"],
                operation_type=OperationType.HTTP_CHECK,
                weight=0.92,
                context_hints=["Web服务", "HTTP状态", "响应时间"]
            ),
            
            # 设备状态相关
            KeywordRule(
                keywords=["设备", "device", "状态", "健康", "性能"],
                operation_type=OperationType.DEVICE_STATUS,
                weight=0.88,
                context_hints=["设备监控", "健康评分", "设备性能"]
            ),
            
            # 端口状态相关
            KeywordRule(
                keywords=["交换机", "switch", "端口状态", "接口"],
                operation_type=OperationType.PORT_STATUS,
                weight=0.87,
                context_hints=["端口down", "端口错误", "端口配置"]
            ),
            
            # IP管理相关
            KeywordRule(
                keywords=["IP地址", "DHCP", "子网", "地址池"],
                operation_type=OperationType.IP_MANAGEMENT,
                weight=0.86,
                context_hints=["IP分配", "地址冲突", "子网配置"]
            ),
            
            # 路由跟踪相关
            KeywordRule(
                keywords=["路由", "traceroute", "路径", "跟踪"],
                operation_type=OperationType.ROUTE_TRACE,
                weight=0.84,
                context_hints=["路由路径", "网络跳数", "路径分析"]
            ),
            
            # 进程检查相关
            KeywordRule(
                keywords=["进程", "process", "服务", "程序"],
                operation_type=OperationType.PROCESS_CHECK,
                weight=0.83,
                context_hints=["进程状态", "服务状态", "程序运行"]
            ),
            
            # 资源检查相关
            KeywordRule(
                keywords=["CPU", "内存", "磁盘", "资源", "负载"],
                operation_type=OperationType.RESOURCE_CHECK,
                weight=0.89,
                context_hints=["资源使用率", "系统负载", "性能指标"]
            ),
        ]
    
    def analyze_text(self, text: str) -> Tuple[OperationType, float, List[str]]:
        """
        分析文本并识别操作类型
        
        Returns:
            操作类型, 置信度, 提取的关键词
        """
        text_lower = text.lower()
        scores = {}
        matched_keywords = []
        
        for rule in self.keyword_rules:
            score = 0
            rule_keywords = []
            
            for keyword in rule.keywords:
                if keyword.lower() in text_lower:
                    score += rule.weight
                    rule_keywords.append(keyword)
            
            if score > 0:
                scores[rule.operation_type] = score
                matched_keywords.extend(rule_keywords)
        
        if not scores:
            return None, 0.0, []
        
        # 获取得分最高的操作类型
        best_operation = max(scores.keys(), key=lambda x: scores[x])
        confidence = min(scores[best_operation], 1.0)
        
        return best_operation, confidence, matched_keywords


class ParameterGenerator:
    """参数生成器 - 基于上下文生成API参数"""
    
    def __init__(self):
        self.interface_mappings = self._initialize_interface_mappings()
        self.extraction_patterns = self._initialize_extraction_patterns()
    
    def _initialize_interface_mappings(self) -> Dict[OperationType, InterfaceMapping]:
        """初始化接口映射配置"""
        return {
            OperationType.DNS_RESOLVE: InterfaceMapping(
                operation_type=OperationType.DNS_RESOLVE,
                api_endpoint="/api/v1/dns/resolve",
                http_method="POST",
                parameter_rules=[
                    ParameterRule("domain", "user_input", r"([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", required=True),
                    ParameterRule("record_type", "default", default_value="A", required=False),
                    ParameterRule("dns_server", "default", default_value="auto", required=False),
                    ParameterRule("timeout", "default", default_value=5, required=False),
                ],
                response_extractors={
                    "primary_ip": "data.primary_ip",
                    "resolved_ips": "data.resolved_ips",
                    "response_time": "data.response_time_ms"
                }
            ),
            
            OperationType.CONNECTIVITY_TEST: InterfaceMapping(
                operation_type=OperationType.CONNECTIVITY_TEST,
                api_endpoint="/api/v1/connectivity/ping",
                http_method="POST",
                parameter_rules=[
                    ParameterRule("target", "previous_result", "primary_ip", required=True),
                    ParameterRule("count", "default", default_value=10, required=False),
                    ParameterRule("timeout", "default", default_value=5, required=False),
                ],
                response_extractors={
                    "connectivity_status": "data.connectivity_status",
                    "packet_loss_rate": "data.packet_loss_rate",
                    "avg_rtt": "data.avg_rtt"
                }
            ),
            
            OperationType.HTTP_CHECK: InterfaceMapping(
                operation_type=OperationType.HTTP_CHECK,
                api_endpoint="/api/v1/connectivity/http-check",
                http_method="POST",
                parameter_rules=[
                    ParameterRule("url", "inferred", required=True),
                    ParameterRule("method", "default", default_value="GET", required=False),
                    ParameterRule("timeout", "default", default_value=10, required=False),
                ],
                response_extractors={
                    "status_code": "data.status_code",
                    "availability_status": "data.availability_status",
                    "response_time": "data.response_time_ms"
                }
            ),
            
            OperationType.DEVICE_STATUS: InterfaceMapping(
                operation_type=OperationType.DEVICE_STATUS,
                api_endpoint="/api/v1/devices/{device_id}/status",
                http_method="GET",
                parameter_rules=[
                    ParameterRule("device_id", "context", r"(SW-\d+|RTR-\d+|[A-Z]+-\d+)", required=True),
                ],
                response_extractors={
                    "health_score": "data.health_score",
                    "cpu_usage": "data.cpu_usage",
                    "memory_usage": "data.memory_usage"
                }
            ),
            
            OperationType.PORT_STATUS: InterfaceMapping(
                operation_type=OperationType.PORT_STATUS,
                api_endpoint="/api/v1/devices/{device_id}/ports",
                http_method="GET",
                parameter_rules=[
                    ParameterRule("device_id", "context", r"(SW-\d+|RTR-\d+)", required=True),
                    ParameterRule("status", "default", default_value="down", required=False),
                ],
                response_extractors={
                    "problem_ports": "data.problem_ports_list",
                    "error_threshold_exceeded": "data.error_threshold_exceeded"
                }
            ),
            
            OperationType.PORT_SCAN: InterfaceMapping(
                operation_type=OperationType.PORT_SCAN,
                api_endpoint="/api/v1/connectivity/port-scan",
                http_method="POST",
                parameter_rules=[
                    ParameterRule("target", "previous_result", "primary_ip", required=True),
                    ParameterRule("ports", "default", default_value="80,443,22,23,21", required=False),
                ],
                response_extractors={
                    "open_ports": "data.open_port_list",
                    "service_summary": "data.service_summary"
                }
            ),
        }
    
    def _initialize_extraction_patterns(self) -> Dict[str, str]:
        """初始化数据提取正则表达式"""
        return {
            "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
            "domain": r"([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
            "device_id": r"(SW-\d+|RTR-\d+|[A-Z]+-\d+)",
            "port_id": r"(Gi\d+/\d+|Fa\d+/\d+|Et\d+/\d+)",
            "url": r"https?://[^\s]+",
        }
    
    def generate_parameters(
        self, 
        operation_type: OperationType, 
        user_input: str, 
        context: Dict[str, Any], 
        previous_results: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        基于操作类型和上下文生成API参数
        
        Args:
            operation_type: 操作类型
            user_input: 用户输入文本
            context: 当前上下文信息
            previous_results: 前一步骤的执行结果
            
        Returns:
            生成的API参数字典
        """
        if operation_type not in self.interface_mappings:
            raise ValueError(f"不支持的操作类型: {operation_type}")
        
        mapping = self.interface_mappings[operation_type]
        parameters = {}
        
        for rule in mapping.parameter_rules:
            param_value = self._generate_single_parameter(
                rule, user_input, context, previous_results
            )
            
            if param_value is not None:
                parameters[rule.param_name] = param_value
            elif rule.required:
                raise ValueError(f"无法生成必需参数: {rule.param_name}")
        
        return parameters
    
    def _generate_single_parameter(
        self, 
        rule: ParameterRule, 
        user_input: str, 
        context: Dict[str, Any], 
        previous_results: List[Dict[str, Any]]
    ) -> Any:
        """生成单个参数值"""
        
        if rule.source_type == "user_input":
            return self._extract_from_user_input(rule, user_input)
        
        elif rule.source_type == "context":
            return self._extract_from_context(rule, context)
        
        elif rule.source_type == "previous_result":
            return self._extract_from_previous_results(rule, previous_results)
        
        elif rule.source_type == "default":
            return rule.default_value
        
        elif rule.source_type == "inferred":
            return self._infer_parameter_value(rule, user_input, context, previous_results)
        
        return None
    
    def _extract_from_user_input(self, rule: ParameterRule, user_input: str) -> Any:
        """从用户输入中提取参数"""
        if rule.extraction_pattern:
            match = re.search(rule.extraction_pattern, user_input)
            if match:
                return match.group(1)
        
        # 尝试使用预定义的提取模式
        for pattern_name, pattern in self.extraction_patterns.items():
            if pattern_name in rule.param_name.lower():
                match = re.search(pattern, user_input)
                if match:
                    return match.group(0)
        
        return None
    
    def _extract_from_context(self, rule: ParameterRule, context: Dict[str, Any]) -> Any:
        """从上下文中提取参数"""
        # 直接查找上下文中的键
        if rule.param_name in context:
            return context[rule.param_name]
        
        # 使用提取模式查找
        if rule.extraction_pattern:
            for key, value in context.items():
                if isinstance(value, str):
                    match = re.search(rule.extraction_pattern, value)
                    if match:
                        return match.group(1)
        
        return None
    
    def _extract_from_previous_results(self, rule: ParameterRule, previous_results: List[Dict[str, Any]]) -> Any:
        """从前一步结果中提取参数"""
        if not previous_results:
            return None
        
        # 从最近的结果开始查找
        for result in reversed(previous_results):
            if rule.extraction_pattern in result:
                return result[rule.extraction_pattern]
            
            # 使用点号路径提取嵌套值
            if "." in rule.extraction_pattern:
                value = self._extract_nested_value(result, rule.extraction_pattern)
                if value is not None:
                    return value
        
        return None
    
    def _infer_parameter_value(
        self, 
        rule: ParameterRule, 
        user_input: str, 
        context: Dict[str, Any], 
        previous_results: List[Dict[str, Any]]
    ) -> Any:
        """智能推理参数值"""
        
        if rule.param_name == "url":
            # 推理URL参数
            # 首先尝试从用户输入提取完整URL
            url_match = re.search(self.extraction_patterns["url"], user_input)
            if url_match:
                return url_match.group(0)
            
            # 从域名构造URL
            domain_match = re.search(self.extraction_patterns["domain"], user_input)
            if domain_match:
                domain = domain_match.group(0)
                return f"http://{domain}"
            
            # 从前一步结果的IP构造URL
            if previous_results:
                for result in reversed(previous_results):
                    if "primary_ip" in result:
                        return f"http://{result['primary_ip']}"
        
        return None
    
    def _extract_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """从嵌套字典中提取值"""
        keys = path.split(".")
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current


class InterfaceInferenceAgent:
    """接口推理智能体 - 核心协调器"""
    
    def __init__(self):
        self.text_analyzer = TextAnalyzer()
        self.parameter_generator = ParameterGenerator()
        self.context_history = []
        
    def process_text_suggestion(
        self, 
        text_suggestion: str, 
        user_input: str = "", 
        context: Dict[str, Any] = None, 
        previous_results: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        处理文本建议，生成API调用配置
        
        Args:
            text_suggestion: 知识库中的文本建议
            user_input: 用户原始输入
            context: 当前上下文
            previous_results: 前序步骤执行结果
            
        Returns:
            API调用配置
        """
        try:
            # 1. 分析文本建议，识别操作类型
            operation_type, confidence, keywords = self.text_analyzer.analyze_text(text_suggestion)
            
            if operation_type is None:
                raise ValueError("无法识别操作类型")
            
            logger.info(f"识别操作类型: {operation_type.value}, 置信度: {confidence:.2f}, 关键词: {keywords}")
            
            # 2. 生成API参数
            context = context or {}
            parameters = self.parameter_generator.generate_parameters(
                operation_type, user_input, context, previous_results
            )
            
            # 3. 获取接口映射信息
            interface_mapping = self.parameter_generator.interface_mappings[operation_type]
            
            # 4. 构造最终的API调用配置
            api_call_config = {
                "operation_type": operation_type.value,
                "confidence": confidence,
                "matched_keywords": keywords,
                "api_call": {
                    "method": interface_mapping.http_method,
                    "endpoint": interface_mapping.api_endpoint.format(**parameters) if "{" in interface_mapping.api_endpoint else interface_mapping.api_endpoint,
                    "parameters": parameters
                },
                "response_extractors": interface_mapping.response_extractors,
                "timestamp": self._get_current_timestamp()
            }
            
            # 5. 更新上下文历史
            self.context_history.append({
                "text_suggestion": text_suggestion,
                "api_call_config": api_call_config,
                "timestamp": api_call_config["timestamp"]
            })
            
            return api_call_config
            
        except Exception as e:
            logger.error(f"处理文本建议时出错: {e}")
            raise
    
    def batch_process_suggestions(
        self, 
        suggestions: List[str], 
        user_input: str = "", 
        context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        批量处理多个文本建议
        
        Returns:
            API调用配置列表
        """
        results = []
        accumulated_results = []
        
        for i, suggestion in enumerate(suggestions):
            try:
                api_config = self.process_text_suggestion(
                    suggestion, user_input, context, accumulated_results
                )
                results.append(api_config)
                
                # 模拟执行结果，用于后续步骤的参数生成
                simulated_result = self._simulate_execution_result(api_config)
                accumulated_results.append(simulated_result)
                
            except Exception as e:
                logger.error(f"处理第{i+1}个建议时出错: {e}")
                results.append({
                    "error": str(e),
                    "suggestion": suggestion
                })
        
        return results
    
    def _simulate_execution_result(self, api_config: Dict[str, Any]) -> Dict[str, Any]:
        """模拟API执行结果，用于参数传递"""
        operation_type = api_config["operation_type"]
        
        # 基于操作类型模拟关键返回字段
        if operation_type == "dns_resolve":
            return {
                "primary_ip": "192.168.1.100",
                "resolved_ips": ["192.168.1.100", "192.168.1.101"],
                "response_time": 45
            }
        elif operation_type == "connectivity_test":
            return {
                "connectivity_status": "reachable",
                "packet_loss_rate": 0.0,
                "avg_rtt": 12.5
            }
        elif operation_type == "device_status":
            return {
                "health_score": 85,
                "cpu_usage": 45.2,
                "memory_usage": 67.8
            }
        
        return {}
    
    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_context_history(self) -> List[Dict[str, Any]]:
        """获取上下文历史"""
        return self.context_history
    
    def clear_context(self):
        """清除上下文历史"""
        self.context_history = []


# 使用示例和测试
if __name__ == "__main__":
    # 创建接口推理智能体
    agent = InterfaceInferenceAgent()
    
    # 测试用例1：DNS解析
    text_suggestion_1 = "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址"
    user_input_1 = "我的网站www.example.com无法访问"
    
    try:
        result_1 = agent.process_text_suggestion(text_suggestion_1, user_input_1)
        print("测试1 - DNS解析:")
        print(json.dumps(result_1, indent=2, ensure_ascii=False))
        print("-" * 50)
    except Exception as e:
        print(f"测试1失败: {e}")
    
    # 测试用例2：连通性测试（基于前一步结果）
    text_suggestion_2 = "测试与网站服务器的网络连通性，检查数据包传输情况"
    previous_results = [{"primary_ip": "93.184.216.34", "resolved_ips": ["93.184.216.34"]}]
    
    try:
        result_2 = agent.process_text_suggestion(
            text_suggestion_2, user_input_1, previous_results=previous_results
        )
        print("测试2 - 连通性测试:")
        print(json.dumps(result_2, indent=2, ensure_ascii=False))
        print("-" * 50)
    except Exception as e:
        print(f"测试2失败: {e}")
    
    # 测试用例3：批量处理
    suggestions = [
        "查询网站域名的DNS解析记录",
        "测试与目标服务器的网络连通性",
        "检查Web服务的可用性和响应状态"
    ]
    
    try:
        batch_results = agent.batch_process_suggestions(suggestions, user_input_1)
        print("测试3 - 批量处理:")
        for i, result in enumerate(batch_results):
            print(f"步骤{i+1}:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print("-" * 30)
    except Exception as e:
        print(f"测试3失败: {e}")