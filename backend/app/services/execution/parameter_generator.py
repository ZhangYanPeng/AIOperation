"""
智能参数生成器
基于上下文自动生成HTTP请求参数
"""
from typing import Dict, List, Any, Optional, Union
import re
import json
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from app.services.knowledge.interface_parser import InterfaceSpec, Parameter, ParameterType
from app.core.logging import get_logger

logger = get_logger(__name__)


class ParameterSource(str, Enum):
    """参数来源"""
    USER_INPUT = "user_input"           # 用户输入
    CONTEXT_EXTRACTION = "context"     # 上下文提取
    PREVIOUS_RESULT = "previous"       # 前一步结果
    DEFAULT_VALUE = "default"          # 默认值
    INTELLIGENT_INFERENCE = "inference" # 智能推理


@dataclass
class ParameterGenerationResult:
    """参数生成结果"""
    parameters: Dict[str, Any]
    confidence: float  # 置信度 0-1
    missing_required: List[str]
    source_mapping: Dict[str, ParameterSource]
    warnings: List[str]
    
    def is_complete(self) -> bool:
        """检查是否包含所有必需参数"""
        return len(self.missing_required) == 0


class ContextExtractor:
    """上下文信息提取器"""
    
    def __init__(self):
        self.ip_pattern = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
        self.device_id_pattern = re.compile(r'\b(?:SW|RT|GW|SRV)-\d+\b')
        self.port_pattern = re.compile(r'\b(?:Gi|Fa|Et)\d+/\d+(?:/\d+)?\b')
        self.domain_pattern = re.compile(r'\b[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*\b')
    
    def extract_network_info(self, text: str) -> Dict[str, Any]:
        """提取网络相关信息"""
        info = {}
        
        # 提取IP地址
        ip_addresses = self.ip_pattern.findall(text)
        if ip_addresses:
            info['ip_addresses'] = list(set(ip_addresses))
            info['primary_ip'] = ip_addresses[0]
        
        # 提取设备ID
        device_ids = self.device_id_pattern.findall(text)
        if device_ids:
            info['device_ids'] = list(set(device_ids))
            info['primary_device'] = device_ids[0]
        
        # 提取端口信息
        ports = self.port_pattern.findall(text)
        if ports:
            info['ports'] = list(set(ports))
            info['primary_port'] = ports[0]
        
        # 提取域名
        domains = self.domain_pattern.findall(text)
        if domains:
            # 过滤掉IP地址，只保留真正的域名
            real_domains = [d[0] if isinstance(d, tuple) else d for d in domains 
                          if '.' in (d[0] if isinstance(d, tuple) else d) 
                          and not self.ip_pattern.match(d[0] if isinstance(d, tuple) else d)]
            if real_domains:
                info['domains'] = list(set(real_domains))
                info['primary_domain'] = real_domains[0]
        
        return info
    
    def extract_problem_keywords(self, text: str) -> List[str]:
        """提取问题关键词"""
        keywords = []
        
        # 网络连通性相关
        connectivity_keywords = ['连接', '连通', 'ping', '无法访问', '超时', '丢包', '网络中断']
        for keyword in connectivity_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        # 端口相关
        port_keywords = ['端口', '接口', 'down', 'up', '故障', '异常']
        for keyword in port_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        # 设备相关
        device_keywords = ['交换机', '路由器', '服务器', '设备', '离线', '重启']
        for keyword in device_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        return keywords
    
    def extract_time_info(self, text: str) -> Dict[str, Any]:
        """提取时间相关信息"""
        time_info = {}
        
        # 查找时间表达式
        time_patterns = [
            r'(\d+)\s*分钟',
            r'(\d+)\s*小时',
            r'(\d+)\s*秒',
            r'timeout[:\s]*(\d+)',
            r'超时[:\s]*(\d+)'
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = int(match.group(1))
                if '分钟' in pattern:
                    time_info['timeout_minutes'] = value
                    time_info['timeout_seconds'] = value * 60
                elif '小时' in pattern:
                    time_info['timeout_hours'] = value
                    time_info['timeout_seconds'] = value * 3600
                elif '秒' in pattern or 'timeout' in pattern:
                    time_info['timeout_seconds'] = value
                break
        
        return time_info


class ParameterMappingRules:
    """参数映射规则"""
    
    def __init__(self):
        self.mapping_rules = {
            # IP地址相关映射
            'target': ['primary_ip', 'ip_addresses'],
            'target_ip': ['primary_ip', 'ip_addresses'],
            'device_ip': ['primary_ip', 'ip_addresses'],
            'host': ['primary_ip', 'primary_domain', 'ip_addresses', 'domains'],
            'source': ['gateway_ip', 'local_ip'],
            'source_ip': ['gateway_ip', 'local_ip'],
            
            # 设备相关映射
            'device_id': ['primary_device', 'device_ids'],
            'device_name': ['primary_device', 'device_ids'],
            
            # 端口相关映射
            'port_id': ['primary_port', 'ports'],
            'interface': ['primary_port', 'ports'],
            
            # 超时相关映射
            'timeout': ['timeout_seconds'],
            'timeout_seconds': ['timeout_seconds'],
            'timeout_minutes': ['timeout_minutes'],
            
            # 计数相关映射
            'count': [5],  # 默认ping次数
            'packet_count': [5],
            'max_hops': [30],  # 默认traceroute跳数
            
            # 大小相关映射
            'packet_size': [64],  # 默认包大小
            'size': [64],
            
            # 类型相关映射
            'test_type': ['ping'],
            'scan_type': ['tcp'],
            'port_type': ['ethernet'],
            'assignment_type': ['static']
        }
    
    def get_mapped_value(self, param_name: str, context: Dict[str, Any]) -> Any:
        """根据参数名从上下文获取映射值"""
        if param_name not in self.mapping_rules:
            return None
        
        for source_key in self.mapping_rules[param_name]:
            if isinstance(source_key, (str, int, float, bool)):
                if isinstance(source_key, str) and source_key in context:
                    value = context[source_key]
                    if isinstance(value, list) and value:
                        return value[0]  # 取第一个值
                    elif not isinstance(value, list):
                        return value
                else:
                    # 直接返回字面量值
                    return source_key
        
        return None


class IntelligentParameterGenerator:
    """智能参数生成器"""
    
    def __init__(self):
        self.context_extractor = ContextExtractor()
        self.mapping_rules = ParameterMappingRules()
        self.default_values = self._init_default_values()
    
    def _init_default_values(self) -> Dict[str, Any]:
        """初始化默认值"""
        return {
            'timeout': 5,
            'count': 5,
            'packet_size': 64,
            'max_hops': 30,
            'test_type': 'ping',
            'scan_type': 'tcp',
            'port_type': 'ethernet',
            'assignment_type': 'static',
            'admin_status': 'up',
            'speed': 'auto',
            'duplex': 'auto',
            'community': 'public',
            'version': '2c'
        }
    
    def generate_parameters(
        self,
        interface_spec: InterfaceSpec,
        context: Dict[str, Any],
        user_provided: Optional[Dict[str, Any]] = None,
        previous_results: Optional[List[Dict[str, Any]]] = None
    ) -> ParameterGenerationResult:
        """生成接口调用参数"""
        
        # 提取上下文信息
        text_context = context.get('problem_description', '') + ' ' + context.get('additional_info', '')
        network_info = self.context_extractor.extract_network_info(text_context)
        time_info = self.context_extractor.extract_time_info(text_context)
        problem_keywords = self.context_extractor.extract_problem_keywords(text_context)
        
        # 合并所有上下文信息
        enriched_context = {
            **context,
            **network_info,
            **time_info,
            'problem_keywords': problem_keywords
        }
        
        logger.info("Context extracted", 
                   network_info=network_info, 
                   time_info=time_info, 
                   keywords=problem_keywords)
        
        # 生成参数
        parameters = {}
        source_mapping = {}
        warnings = []
        missing_required = []
        confidence_scores = []
        
        # 处理各类参数
        for param_type in ['path', 'query', 'body']:
            param_list = interface_spec.parameters.get(param_type, [])
            
            for param in param_list:
                param_name = param.name
                
                # 优先使用用户提供的参数
                if user_provided and param_name in user_provided:
                    parameters[param_name] = user_provided[param_name]
                    source_mapping[param_name] = ParameterSource.USER_INPUT
                    confidence_scores.append(1.0)
                
                # 尝试从上下文映射
                elif self._try_context_mapping(param, enriched_context, parameters, source_mapping, confidence_scores):
                    pass
                
                # 尝试从前一步结果获取
                elif self._try_previous_results(param, previous_results, parameters, source_mapping, confidence_scores):
                    pass
                
                # 使用默认值
                elif self._try_default_value(param, parameters, source_mapping, confidence_scores):
                    pass
                
                # 智能推理生成
                elif self._try_intelligent_inference(param, enriched_context, parameters, source_mapping, confidence_scores, warnings):
                    pass
                
                # 必需参数缺失
                elif param.required:
                    missing_required.append(param_name)
                    warnings.append(f"必需参数 {param_name} 无法生成")
        
        # 计算总体置信度
        overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
        
        # 特殊处理：确保关键参数的合理性
        self._validate_and_adjust_parameters(parameters, interface_spec, warnings)
        
        result = ParameterGenerationResult(
            parameters=parameters,
            confidence=overall_confidence,
            missing_required=missing_required,
            source_mapping=source_mapping,
            warnings=warnings
        )
        
        logger.info("Parameters generated", 
                   params_count=len(parameters),
                   confidence=overall_confidence,
                   missing=len(missing_required))
        
        return result
    
    def _try_context_mapping(
        self, 
        param: Parameter, 
        context: Dict[str, Any], 
        parameters: Dict[str, Any],
        source_mapping: Dict[str, ParameterSource],
        confidence_scores: List[float]
    ) -> bool:
        """尝试从上下文映射参数"""
        mapped_value = self.mapping_rules.get_mapped_value(param.name, context)
        
        if mapped_value is not None:
            # 类型转换
            converted_value = self._convert_parameter_type(mapped_value, param.type)
            if converted_value is not None:
                parameters[param.name] = converted_value
                source_mapping[param.name] = ParameterSource.CONTEXT_EXTRACTION
                confidence_scores.append(0.9)
                return True
        
        return False
    
    def _try_previous_results(
        self,
        param: Parameter,
        previous_results: Optional[List[Dict[str, Any]]],
        parameters: Dict[str, Any],
        source_mapping: Dict[str, ParameterSource],
        confidence_scores: List[float]
    ) -> bool:
        """尝试从前一步结果获取参数"""
        if not previous_results:
            return False
        
        # 查找相关的前一步结果
        for result in previous_results:
            extracted_data = result.get('extracted_data', {})
            response_data = result.get('response_data', {})
            
            # 在提取的数据中查找
            if param.name in extracted_data:
                value = extracted_data[param.name]
                converted_value = self._convert_parameter_type(value, param.type)
                if converted_value is not None:
                    parameters[param.name] = converted_value
                    source_mapping[param.name] = ParameterSource.PREVIOUS_RESULT
                    confidence_scores.append(0.8)
                    return True
            
            # 在响应数据中查找
            if isinstance(response_data, dict):
                value = self._deep_find_key(response_data, param.name)
                if value is not None:
                    converted_value = self._convert_parameter_type(value, param.type)
                    if converted_value is not None:
                        parameters[param.name] = converted_value
                        source_mapping[param.name] = ParameterSource.PREVIOUS_RESULT
                        confidence_scores.append(0.7)
                        return True
        
        return False
    
    def _try_default_value(
        self,
        param: Parameter,
        parameters: Dict[str, Any],
        source_mapping: Dict[str, ParameterSource],
        confidence_scores: List[float]
    ) -> bool:
        """尝试使用默认值"""
        # 参数定义中的默认值优先
        if param.default is not None:
            parameters[param.name] = param.default
            source_mapping[param.name] = ParameterSource.DEFAULT_VALUE
            confidence_scores.append(0.6)
            return True
        
        # 系统预定义的默认值
        if param.name in self.default_values:
            value = self.default_values[param.name]
            converted_value = self._convert_parameter_type(value, param.type)
            if converted_value is not None:
                parameters[param.name] = converted_value
                source_mapping[param.name] = ParameterSource.DEFAULT_VALUE
                confidence_scores.append(0.5)
                return True
        
        return False
    
    def _try_intelligent_inference(
        self,
        param: Parameter,
        context: Dict[str, Any],
        parameters: Dict[str, Any],
        source_mapping: Dict[str, ParameterSource],
        confidence_scores: List[float],
        warnings: List[str]
    ) -> bool:
        """尝试智能推理生成参数"""
        inferred_value = None
        confidence = 0.3
        
        # 基于参数名称的智能推理
        param_name_lower = param.name.lower()
        
        # IP地址相关推理
        if 'ip' in param_name_lower or 'target' in param_name_lower or 'host' in param_name_lower:
            if context.get('ip_addresses'):
                inferred_value = context['ip_addresses'][0]
                confidence = 0.6
            else:
                # 生成测试IP
                inferred_value = "192.168.1.100"
                confidence = 0.2
                warnings.append(f"为参数 {param.name} 生成了测试IP地址")
        
        # 设备ID推理
        elif 'device' in param_name_lower and 'id' in param_name_lower:
            if context.get('device_ids'):
                inferred_value = context['device_ids'][0]
                confidence = 0.6
            else:
                # 基于IP推理设备ID
                if context.get('ip_addresses'):
                    ip = context['ip_addresses'][0]
                    last_octet = ip.split('.')[-1]
                    inferred_value = f"SW-{last_octet.zfill(3)}"
                    confidence = 0.3
        
        # 端口推理
        elif 'port' in param_name_lower:
            if context.get('ports'):
                inferred_value = context['ports'][0]
                confidence = 0.6
            elif param.type == ParameterType.ARRAY:
                # 生成常见端口列表
                inferred_value = [22, 80, 443, 3389]
                confidence = 0.4
        
        # 数量推理
        elif 'count' in param_name_lower or 'limit' in param_name_lower:
            inferred_value = 5  # 默认5次
            confidence = 0.5
        
        # 超时推理
        elif 'timeout' in param_name_lower:
            timeout_seconds = context.get('timeout_seconds', 5)
            inferred_value = timeout_seconds
            confidence = 0.5
        
        if inferred_value is not None:
            converted_value = self._convert_parameter_type(inferred_value, param.type)
            if converted_value is not None:
                parameters[param.name] = converted_value
                source_mapping[param.name] = ParameterSource.INTELLIGENT_INFERENCE
                confidence_scores.append(confidence)
                return True
        
        return False
    
    def _convert_parameter_type(self, value: Any, target_type: ParameterType) -> Any:
        """转换参数类型"""
        try:
            if target_type == ParameterType.STRING:
                return str(value)
            elif target_type == ParameterType.INTEGER:
                if isinstance(value, str) and value.isdigit():
                    return int(value)
                elif isinstance(value, (int, float)):
                    return int(value)
            elif target_type == ParameterType.NUMBER:
                if isinstance(value, (int, float)):
                    return float(value)
                elif isinstance(value, str):
                    return float(value)
            elif target_type == ParameterType.BOOLEAN:
                if isinstance(value, bool):
                    return value
                elif isinstance(value, str):
                    return value.lower() in ['true', 'yes', '1', 'on', 'enabled']
                elif isinstance(value, int):
                    return bool(value)
            elif target_type == ParameterType.ARRAY:
                if isinstance(value, list):
                    return value
                else:
                    return [value]
            elif target_type == ParameterType.OBJECT:
                if isinstance(value, dict):
                    return value
                else:
                    return {"value": value}
            else:
                return value
        except (ValueError, TypeError):
            return None
        
        return None
    
    def _deep_find_key(self, obj: Dict[str, Any], key: str) -> Any:
        """深度查找字典中的键"""
        if key in obj:
            return obj[key]
        
        for k, v in obj.items():
            if isinstance(v, dict):
                result = self._deep_find_key(v, key)
                if result is not None:
                    return result
        
        return None
    
    def _validate_and_adjust_parameters(
        self, 
        parameters: Dict[str, Any], 
        interface_spec: InterfaceSpec,
        warnings: List[str]
    ):
        """验证和调整参数"""
        # 确保数值参数在合理范围内
        if 'timeout' in parameters:
            timeout = parameters['timeout']
            if timeout < 1:
                parameters['timeout'] = 1
                warnings.append("timeout值过小，已调整为1")
            elif timeout > 300:
                parameters['timeout'] = 300
                warnings.append("timeout值过大，已调整为300")
        
        if 'count' in parameters:
            count = parameters['count']
            if count < 1:
                parameters['count'] = 1
                warnings.append("count值过小，已调整为1")
            elif count > 100:
                parameters['count'] = 10
                warnings.append("count值过大，已调整为10")
        
        # 验证IP地址格式
        ip_params = ['target', 'target_ip', 'device_ip', 'source', 'source_ip']
        for param_name in ip_params:
            if param_name in parameters:
                ip_value = parameters[param_name]
                if isinstance(ip_value, str) and not self._is_valid_ip(ip_value):
                    warnings.append(f"参数 {param_name} 的IP地址格式可能不正确: {ip_value}")
    
    def _is_valid_ip(self, ip_str: str) -> bool:
        """验证IP地址格式"""
        parts = ip_str.split('.')
        if len(parts) != 4:
            return False
        
        try:
            for part in parts:
                num = int(part)
                if not 0 <= num <= 255:
                    return False
            return True
        except ValueError:
            return False


# 全局参数生成器实例
_parameter_generator: Optional[IntelligentParameterGenerator] = None


def get_parameter_generator() -> IntelligentParameterGenerator:
    """获取参数生成器实例"""
    global _parameter_generator
    if _parameter_generator is None:
        _parameter_generator = IntelligentParameterGenerator()
    return _parameter_generator