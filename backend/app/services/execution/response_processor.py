"""
响应处理器
解析和提取接口返回的关键信息
"""
from typing import Dict, List, Any, Optional, Union, Tuple
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

from app.services.execution.http_client import HttpResponse
from app.services.knowledge.interface_parser import InterfaceSpec, ResponseSchema
from app.core.logging import get_logger

logger = get_logger(__name__)


class ResponseStatus(str, Enum):
    """响应状态"""
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass
class ExtractedData:
    """提取的关键数据"""
    primary_metrics: Dict[str, Any] = field(default_factory=dict)
    secondary_data: Dict[str, Any] = field(default_factory=dict)
    status_indicators: Dict[str, Any] = field(default_factory=dict)
    error_info: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_metrics": self.primary_metrics,
            "secondary_data": self.secondary_data,
            "status_indicators": self.status_indicators,
            "error_info": self.error_info,
            "metadata": self.metadata
        }


@dataclass 
class ProcessedResponse:
    """处理后的响应"""
    status: ResponseStatus
    success: bool
    message: str
    extracted_data: ExtractedData
    raw_response: HttpResponse
    processing_time_ms: float
    confidence: float = 1.0
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "success": self.success,
            "message": self.message,
            "extracted_data": self.extracted_data.to_dict(),
            "confidence": self.confidence,
            "warnings": self.warnings,
            "processing_time_ms": self.processing_time_ms
        }


class ResponsePatternMatcher:
    """响应模式匹配器"""
    
    def __init__(self):
        self.patterns = self._init_patterns()
    
    def _init_patterns(self) -> Dict[str, Dict[str, Any]]:
        """初始化匹配模式"""
        return {
            # 网络连通性测试响应模式
            "ping_test": {
                "indicators": [
                    "ping", "packet", "loss", "rtt", "connectivity"
                ],
                "success_patterns": [
                    r"packets?\s+(?:transmitted|sent):\s*(\d+)",
                    r"packets?\s+(?:received):\s*(\d+)",
                    r"packet\s+loss:\s*([0-9.]+)%",
                    r"(?:avg|average)\s+(?:rtt|time):\s*([0-9.]+)(?:\s*ms)?",
                    r"success\s+(?:rate|count):\s*(\d+)"
                ],
                "failure_patterns": [
                    r"100%\s+packet\s+loss",
                    r"destination\s+unreachable",
                    r"request\s+timeout",
                    r"network\s+unreachable"
                ]
            },
            
            # 端口状态响应模式
            "port_status": {
                "indicators": [
                    "port", "interface", "status", "admin", "operational"
                ],
                "success_patterns": [
                    r"(?:admin_)?status\"?:\s*\"?(up|down|testing)\"?",
                    r"operational_status\"?:\s*\"?(up|down|testing)\"?",
                    r"port_id\"?:\s*\"?([^\"]+)\"?",
                    r"speed\"?:\s*\"?([^\"]+)\"?",
                    r"duplex\"?:\s*\"?(full|half|auto)\"?"
                ],
                "failure_patterns": [
                    r"port\s+not\s+found",
                    r"device\s+not\s+found",
                    r"access\s+denied"
                ]
            },
            
            # 设备状态响应模式
            "device_status": {
                "indicators": [
                    "device", "health", "status", "uptime", "cpu", "memory"
                ],
                "success_patterns": [
                    r"(?:device_)?status\"?:\s*\"?(online|offline|maintenance)\"?",
                    r"health_score\"?:\s*([0-9.]+)",
                    r"cpu_usage\"?:\s*([0-9.]+)",
                    r"memory_usage\"?:\s*([0-9.]+)",
                    r"uptime_seconds\"?:\s*(\d+)",
                    r"temperature\"?:\s*([0-9.]+)"
                ],
                "failure_patterns": [
                    r"device\s+offline",
                    r"device\s+not\s+responding",
                    r"connection\s+timeout"
                ]
            },
            
            # IP地址管理响应模式
            "ip_management": {
                "indicators": [
                    "ip", "address", "subnet", "assignment", "lease"
                ],
                "success_patterns": [
                    r"ip_address\"?:\s*\"?([0-9.]+)\"?",
                    r"(?:assignment_)?status\"?:\s*\"?(assigned|available|reserved)\"?",
                    r"mac_address\"?:\s*\"?([0-9a-fA-F:]+)\"?",
                    r"hostname\"?:\s*\"?([^\"]+)\"?",
                    r"subnet\"?:\s*\"?([^\"]+)\"?"
                ],
                "failure_patterns": [
                    r"ip\s+conflict",
                    r"address\s+not\s+available",
                    r"invalid\s+subnet"
                ]
            },
            
            # SNMP响应模式
            "snmp_query": {
                "indicators": [
                    "snmp", "oid", "walk", "get", "community"
                ],
                "success_patterns": [
                    r"oid\"?:\s*\"?([0-9.]+)\"?",
                    r"value\"?:\s*\"?([^\"]+)\"?",
                    r"type\"?:\s*\"?(STRING|INTEGER|Counter|Gauge)\"?",
                    r"total_results\"?:\s*(\d+)"
                ],
                "failure_patterns": [
                    r"snmp\s+timeout",
                    r"community\s+string\s+incorrect",
                    r"no\s+such\s+object"
                ]
            }
        }
    
    def match_response_type(self, response_data: Dict[str, Any], interface_name: str = "") -> Optional[str]:
        """匹配响应类型"""
        response_text = json.dumps(response_data).lower()
        
        # 根据接口名称优先匹配
        if interface_name:
            interface_lower = interface_name.lower()
            for pattern_name in self.patterns.keys():
                if any(keyword in interface_lower for keyword in pattern_name.split('_')):
                    return pattern_name
        
        # 根据内容匹配
        best_match = None
        max_indicators = 0
        
        for pattern_name, pattern_config in self.patterns.items():
            indicators = pattern_config.get("indicators", [])
            match_count = sum(1 for indicator in indicators if indicator in response_text)
            
            if match_count > max_indicators:
                max_indicators = match_count
                best_match = pattern_name
        
        return best_match if max_indicators > 0 else None
    
    def extract_by_pattern(self, response_data: Dict[str, Any], pattern_name: str) -> Dict[str, Any]:
        """根据模式提取数据"""
        if pattern_name not in self.patterns:
            return {}
        
        pattern_config = self.patterns[pattern_name]
        extracted = {}
        response_text = json.dumps(response_data)
        
        # 提取成功模式的数据
        for pattern in pattern_config.get("success_patterns", []):
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            if matches:
                # 根据正则表达式内容推断字段名
                field_name = self._infer_field_name(pattern)
                if len(matches) == 1:
                    extracted[field_name] = matches[0]
                else:
                    extracted[field_name] = matches
        
        # 检查失败模式
        for pattern in pattern_config.get("failure_patterns", []):
            if re.search(pattern, response_text, re.IGNORECASE):
                extracted["failure_detected"] = True
                extracted["failure_pattern"] = pattern
                break
        
        return extracted
    
    def _infer_field_name(self, pattern: str) -> str:
        """从正则表达式推断字段名"""
        # 提取模式中的关键词
        keywords = re.findall(r'([a-zA-Z_]+)', pattern)
        
        # 过滤掉正则表达式关键字
        regex_keywords = {'transmitted', 'sent', 'received', 'status', 'id', 'usage', 'address', 'value', 'type'}
        meaningful_keywords = [kw for kw in keywords if kw.lower() not in regex_keywords and len(kw) > 1]
        
        if meaningful_keywords:
            return '_'.join(meaningful_keywords[:2]).lower()
        elif keywords:
            return keywords[0].lower()
        else:
            return "extracted_value"


class NetworkResponseProcessor:
    """网络接口响应专用处理器"""
    
    def __init__(self):
        self.extractors = {
            "ping_test": self._extract_ping_data,
            "port_status": self._extract_port_data,
            "device_status": self._extract_device_data,
            "ip_management": self._extract_ip_data,
            "snmp_query": self._extract_snmp_data
        }
    
    def process(self, response_data: Dict[str, Any], pattern_name: str) -> ExtractedData:
        """处理特定类型的网络响应"""
        extractor = self.extractors.get(pattern_name)
        if extractor:
            return extractor(response_data)
        else:
            return self._extract_generic_data(response_data)
    
    def _extract_ping_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取ping测试数据"""
        extracted = ExtractedData()
        
        # 查找数据部分
        test_data = data.get('data', data)
        
        # 主要指标
        extracted.primary_metrics = {
            "packets_sent": test_data.get('packets_sent', 0),
            "packets_received": test_data.get('packets_received', 0),
            "packet_loss": test_data.get('packet_loss', '100%'),
            "avg_rtt": test_data.get('avg_rtt', 0),
            "success_rate": self._calculate_success_rate(test_data)
        }
        
        # 状态指标
        loss_str = str(test_data.get('packet_loss', '100%'))
        loss_percent = float(loss_str.replace('%', '')) if loss_str.replace('%', '').replace('.', '').isdigit() else 100
        
        # 移除硬编码的阈值判断，这些判断应该由知识库驱动的解析器处理
        extracted.status_indicators = {
            "packet_loss_percent": loss_percent,
            "avg_response_time": test_data.get('avg_rtt', 1000),
            "test_status": test_data.get('status', 'unknown')
        }
        
        # 次要数据
        extracted.secondary_data = {
            "target": test_data.get('target', ''),
            "min_rtt": test_data.get('min_rtt'),
            "max_rtt": test_data.get('max_rtt'),
            "std_dev": test_data.get('std_dev')
        }
        
        return extracted
    
    def _extract_port_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取端口状态数据"""
        extracted = ExtractedData()
        
        # 处理单个端口或端口列表
        ports_data = data.get('data', {})
        ports = ports_data.get('ports', [])
        
        if not ports and 'port_id' in ports_data:
            # 单个端口
            ports = [ports_data]
        
        if ports:
            # 统计端口状态
            total_ports = len(ports)
            up_ports = sum(1 for p in ports if p.get('status') == 'up')
            down_ports = sum(1 for p in ports if p.get('status') == 'down')
            
            extracted.primary_metrics = {
                "total_ports": total_ports,
                "up_ports": up_ports,
                "down_ports": down_ports,
                "port_health_ratio": up_ports / total_ports if total_ports > 0 else 0
            }
            
            # 状态指标 - 移除硬编码的业务判断逻辑
            extracted.status_indicators = {
                "total_ports": total_ports,
                "up_ports": up_ports,
                "down_ports": down_ports,
                "port_up_ratio": up_ports / total_ports if total_ports > 0 else 0
            }
            
            # 详细端口信息
            extracted.secondary_data = {
                "port_details": [
                    {
                        "port_id": p.get('port_id'),
                        "status": p.get('status'),
                        "admin_status": p.get('admin_status'),
                        "speed": p.get('speed'),
                        "duplex": p.get('duplex')
                    }
                    for p in ports
                ]
            }
        
        return extracted
    
    def _extract_device_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取设备状态数据"""
        extracted = ExtractedData()
        
        device_data = data.get('data', data)
        
        # 主要指标
        extracted.primary_metrics = {
            "health_score": device_data.get('health_score', 0),
            "cpu_usage": device_data.get('cpu_usage', 0),
            "memory_usage": device_data.get('memory_usage', 0),
            "uptime_hours": device_data.get('uptime_seconds', 0) / 3600 if device_data.get('uptime_seconds') else 0
        }
        
        # 状态指标
        health_score = device_data.get('health_score', 0)
        cpu_usage = device_data.get('cpu_usage', 0)
        memory_usage = device_data.get('memory_usage', 0)
        
        # 移除硬编码的阈值判断，将原始数值提供给知识库驱动的解析器
        extracted.status_indicators = {
            "device_status": device_data.get('status', 'unknown'),
            "health_score": health_score,
            "cpu_usage_percent": cpu_usage,
            "memory_usage_percent": memory_usage
        }
        
        # 系统信息
        extracted.secondary_data = {
            "device_id": device_data.get('device_id'),
            "temperature": device_data.get('temperature'),
            "fan_status": device_data.get('fan_status'),
            "power_status": device_data.get('power_status'),
            "interface_summary": device_data.get('interfaces', {})
        }
        
        return extracted
    
    def _extract_ip_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取IP地址管理数据"""
        extracted = ExtractedData()
        
        ip_data = data.get('data', data)
        
        # IP地址信息
        extracted.primary_metrics = {
            "ip_address": ip_data.get('ip_address'),
            "assignment_status": ip_data.get('status'),
            "subnet_utilization": ip_data.get('usage', {}).get('utilization', 0) if 'usage' in ip_data else 0
        }
        
        # 移除硬编码的状态判断，提供原始数据
        extracted.status_indicators = {
            "ip_status": status,
            "assignment_raw_status": status,
            "assignment_type": ip_data.get('assignment_type', 'unknown')
        }
        
        # 详细信息
        extracted.secondary_data = {
            "mac_address": ip_data.get('mac_address'),
            "hostname": ip_data.get('hostname'),
            "subnet_info": ip_data.get('subnet', {}),
            "lease_info": ip_data.get('lease_info', {}),
            "dns_records": ip_data.get('dns_records', [])
        }
        
        return extracted
    
    def _extract_snmp_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取SNMP查询数据"""
        extracted = ExtractedData()
        
        snmp_data = data.get('data', data)
        results = snmp_data.get('results', [])
        
        # 主要指标
        extracted.primary_metrics = {
            "total_results": len(results),
            "query_time": snmp_data.get('response_time', 0),
            "success_rate": 1.0 if results else 0.0
        }
        
        # 移除硬编码的状态判断
        extracted.status_indicators = {
            "query_success": bool(results),
            "response_time_ms": snmp_data.get('response_time', 0),
            "results_count": len(results)
        }
        
        # SNMP结果
        extracted.secondary_data = {
            "device_ip": snmp_data.get('device_ip'),
            "oid": snmp_data.get('oid'),
            "snmp_results": [
                {
                    "oid": r.get('oid'),
                    "value": r.get('value'),
                    "type": r.get('type')
                }
                for r in results
            ]
        }
        
        return extracted
    
    def _extract_generic_data(self, data: Dict[str, Any]) -> ExtractedData:
        """提取通用数据"""
        extracted = ExtractedData()
        
        # 简单的通用提取逻辑
        extracted.secondary_data = data
        
        # 尝试提取常见的状态信息
        if 'status' in data:
            extracted.status_indicators['response_status'] = data['status']
        
        if 'code' in data:
            extracted.status_indicators['response_code'] = data['code']
        
        return extracted
    
    def _calculate_success_rate(self, data: Dict[str, Any]) -> float:
        """计算成功率"""
        sent = data.get('packets_sent', 0)
        received = data.get('packets_received', 0)
        
        if sent > 0:
            return received / sent
        else:
            return 0.0


class ResponseProcessor:
    """响应处理器主类"""
    
    def __init__(self):
        self.pattern_matcher = ResponsePatternMatcher()
        self.network_processor = NetworkResponseProcessor()
    
    def process_response(
        self, 
        http_response: HttpResponse, 
        interface_spec: Optional[InterfaceSpec] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> ProcessedResponse:
        """处理HTTP响应"""
        start_time = datetime.now()
        
        try:
            # 确定响应状态
            response_status = self._determine_response_status(http_response)
            
            # 解析响应数据
            response_data = self._parse_response_data(http_response)
            
            # 匹配响应类型
            interface_name = interface_spec.name if interface_spec else ""
            pattern_name = self.pattern_matcher.match_response_type(response_data, interface_name)
            
            # 提取关键数据
            if pattern_name:
                extracted_data = self.network_processor.process(response_data, pattern_name)
                confidence = 0.9
            else:
                extracted_data = self.network_processor._extract_generic_data(response_data)
                confidence = 0.5
            
            # 判断业务成功状态
            business_success = self._determine_business_success(response_data, extracted_data)
            
            # 生成处理消息
            message = self._generate_message(response_status, business_success, extracted_data)
            
            # 收集警告
            warnings = self._collect_warnings(http_response, response_data, extracted_data)
            
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            
            processed_response = ProcessedResponse(
                status=response_status,
                success=business_success,
                message=message,
                extracted_data=extracted_data,
                raw_response=http_response,
                processing_time_ms=processing_time,
                confidence=confidence,
                warnings=warnings
            )
            
            logger.info("Response processed",
                       status=response_status,
                       success=business_success,
                       pattern=pattern_name,
                       confidence=confidence,
                       processing_time_ms=processing_time)
            
            return processed_response
            
        except Exception as e:
            logger.error("Response processing failed", error=str(e))
            
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return ProcessedResponse(
                status=ResponseStatus.ERROR,
                success=False,
                message=f"响应处理失败: {str(e)}",
                extracted_data=ExtractedData(),
                raw_response=http_response,
                processing_time_ms=processing_time,
                confidence=0.0,
                warnings=[f"处理异常: {str(e)}"]
            )
    
    def _determine_response_status(self, http_response: HttpResponse) -> ResponseStatus:
        """确定响应状态"""
        if http_response.is_success:
            return ResponseStatus.SUCCESS
        elif http_response.is_client_error:
            return ResponseStatus.FAILED
        elif http_response.is_server_error:
            return ResponseStatus.ERROR
        else:
            return ResponseStatus.UNKNOWN
    
    def _parse_response_data(self, http_response: HttpResponse) -> Dict[str, Any]:
        """解析响应数据"""
        if http_response.json_data:
            return http_response.json_data
        
        # 尝试解析文本内容
        try:
            return json.loads(http_response.text)
        except json.JSONDecodeError:
            return {"raw_text": http_response.text}
    
    def _determine_business_success(self, response_data: Dict[str, Any], extracted_data: ExtractedData) -> bool:
        """
        简化的业务成功判断 - 移除所有硬编码逻辑
        将复杂判断交给知识库驱动的解析器处理
        """
        # 只检查基本的HTTP状态码
        code = response_data.get('code', 200)
        if code >= 400:
            return False
        
        # 检查显式的错误状态
        status = response_data.get('status', 'success')
        if status in ['failed', 'error']:
            return False
        
        # 其他所有业务逻辑判断都移除，交给知识库驱动的系统处理
        return True
    
    def _generate_message(self, status: ResponseStatus, success: bool, extracted_data: ExtractedData) -> str:
        """
        简化的消息生成 - 移除硬编码的业务逻辑
        复杂的业务消息由知识库驱动的系统生成
        """
        if not success:
            return "操作执行失败"
        
        # 只返回基本的成功消息，具体内容由知识库驱动的解析器生成
        return "操作执行成功"
    
    def _collect_warnings(
        self, 
        http_response: HttpResponse, 
        response_data: Dict[str, Any], 
        extracted_data: ExtractedData
    ) -> List[str]:
        """收集警告信息"""
        warnings = []
        
        # HTTP层面的警告
        if http_response.retry_count > 0:
            warnings.append(f"请求重试了 {http_response.retry_count} 次")
        
        if http_response.elapsed_ms > 10000:
            warnings.append(f"响应时间较长: {http_response.elapsed_ms:.0f}ms")
        
        # 业务层面的警告
        if 'connectivity_status' in extracted_data.status_indicators:
            if extracted_data.status_indicators['connectivity_status'] == 'poor':
                warnings.append("网络连接质量较差")
        
        if 'cpu_level' in extracted_data.status_indicators:
            if extracted_data.status_indicators['cpu_level'] == 'high':
                warnings.append("设备CPU使用率较高")
        
        if 'memory_level' in extracted_data.status_indicators:
            if extracted_data.status_indicators['memory_level'] == 'high':
                warnings.append("设备内存使用率较高")
        
        return warnings


# 全局响应处理器实例
_response_processor: Optional[ResponseProcessor] = None


def get_response_processor() -> ResponseProcessor:
    """获取响应处理器实例"""
    global _response_processor
    if _response_processor is None:
        _response_processor = ResponseProcessor()
    return _response_processor