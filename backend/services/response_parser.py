"""
结果解析服务 - API响应智能解析

本模块实现对网管系统API响应的智能解析，提取关键信息并转换为业务可理解的格式。
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ResponseStatus(Enum):
    """响应状态枚举"""
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success" 
    FAILURE = "failure"
    ERROR = "error"


@dataclass
class ParsedResult:
    """解析后的结果"""
    operation_type: str
    status: ResponseStatus
    business_message: str
    key_data: Dict[str, Any]
    next_step_params: Dict[str, Any]
    suggestions: List[str]
    raw_response: Dict[str, Any]


class ResponseParser:
    """响应解析器核心类"""
    
    def __init__(self):
        self.parsing_rules = self._initialize_parsing_rules()
        self.status_mappings = self._initialize_status_mappings()
    
    def _initialize_parsing_rules(self) -> Dict[str, Dict]:
        """初始化解析规则"""
        return {
            "dns_resolve": {
                "key_fields": ["primary_ip", "resolved_ips", "response_time_ms"],
                "success_indicators": ["primary_ip"],
                "business_template": "域名{domain}成功解析到IP地址{primary_ip}",
                "next_params": {"ping_target": "primary_ip", "target_ip": "primary_ip"}
            },
            
            "connectivity_test": {
                "key_fields": ["connectivity_status", "packet_loss_rate", "avg_rtt"],
                "success_indicators": ["connectivity_status"],
                "business_template": "网络连通性{status_desc}，丢包率{packet_loss}%",
                "next_params": {"target_ip": "target", "traceroute_target": "target"}
            },
            
            "http_check": {
                "key_fields": ["status_code", "availability_status", "response_time_ms"],
                "success_indicators": ["status_code"],
                "business_template": "HTTP服务{availability_desc}，状态码{status_code}",
                "next_params": {"service_url": "url"}
            },
            
            "device_status": {
                "key_fields": ["health_score", "cpu_usage", "memory_usage"],
                "success_indicators": ["health_score"],
                "business_template": "设备健康度{health_score}分，CPU使用率{cpu_usage}%",
                "next_params": {"device_id": "device_id"}
            },
            
            "port_status": {
                "key_fields": ["problem_ports_list", "error_threshold_exceeded"],
                "success_indicators": ["problem_ports_list"],
                "business_template": "发现{port_count}个问题端口：{port_list}",
                "next_params": {"problem_ports": "problem_ports_list"}
            }
        }
    
    def _initialize_status_mappings(self) -> Dict[str, Dict]:
        """初始化状态映射"""
        return {
            "connectivity_status": {
                "fully_reachable": "正常",
                "reachable_with_loss": "异常(有丢包)",
                "barely_reachable": "连通性差",
                "unreachable": "完全不通"
            },
            
            "availability_status": {
                "available": "可用",
                "degraded": "降级",
                "unavailable": "不可用",
                "unreachable": "无法访问"
            }
        }
    
    def parse_response(self, operation_type: str, api_response: Dict[str, Any], 
                      request_params: Dict[str, Any] = None) -> ParsedResult:
        """解析API响应"""
        try:
            # 获取解析规则
            if operation_type not in self.parsing_rules:
                raise ValueError(f"不支持的操作类型: {operation_type}")
            
            rule = self.parsing_rules[operation_type]
            
            # 检查响应状态
            response_status = self._determine_response_status(api_response, rule)
            
            # 提取关键数据
            key_data = self._extract_key_data(api_response, rule["key_fields"])
            
            # 生成业务消息
            business_message = self._generate_business_message(
                operation_type, key_data, rule, request_params
            )
            
            # 生成下一步参数
            next_step_params = self._generate_next_step_params(
                key_data, rule, request_params
            )
            
            # 生成建议
            suggestions = self._generate_suggestions(operation_type, key_data, response_status)
            
            return ParsedResult(
                operation_type=operation_type,
                status=response_status,
                business_message=business_message,
                key_data=key_data,
                next_step_params=next_step_params,
                suggestions=suggestions,
                raw_response=api_response
            )
            
        except Exception as e:
            logger.error(f"解析响应时出错: {e}")
            return self._create_error_result(operation_type, str(e), api_response)
    
    def _determine_response_status(self, response: Dict[str, Any], rule: Dict) -> ResponseStatus:
        """判断响应状态"""
        # 检查HTTP状态码
        if response.get("code", 200) != 200:
            return ResponseStatus.ERROR
        
        data = response.get("data", {})
        
        # 检查关键成功指标
        for indicator in rule["success_indicators"]:
            if indicator not in data or data[indicator] is None:
                return ResponseStatus.FAILURE
        
        # 特殊状态判断
        if "connectivity_status" in data:
            status = data["connectivity_status"]
            if status in ["unreachable"]:
                return ResponseStatus.FAILURE
            elif status in ["reachable_with_loss", "barely_reachable"]:
                return ResponseStatus.PARTIAL_SUCCESS
        
        return ResponseStatus.SUCCESS
    
    def _extract_key_data(self, response: Dict[str, Any], key_fields: List[str]) -> Dict[str, Any]:
        """提取关键数据"""
        data = response.get("data", {})
        extracted = {}
        
        for field in key_fields:
            if field in data:
                extracted[field] = data[field]
        
        return extracted
    
    def _generate_business_message(self, operation_type: str, key_data: Dict[str, Any], 
                                  rule: Dict, request_params: Dict[str, Any] = None) -> str:
        """生成业务消息"""
        template = rule.get("business_template", "操作完成")
        
        # 准备模板变量
        template_vars = key_data.copy()
        if request_params:
            template_vars.update(request_params)
        
        # 处理特殊映射
        self._process_template_mappings(template_vars)
        
        try:
            return template.format(**template_vars)
        except KeyError as e:
            logger.warning(f"模板变量缺失: {e}")
            return f"{operation_type}操作完成，获取到{len(key_data)}项关键数据"
    
    def _process_template_mappings(self, template_vars: Dict[str, Any]):
        """处理模板变量映射"""
        # 连通性状态映射
        if "connectivity_status" in template_vars:
            status = template_vars["connectivity_status"]
            template_vars["status_desc"] = self.status_mappings["connectivity_status"].get(status, status)
        
        # 可用性状态映射
        if "availability_status" in template_vars:
            status = template_vars["availability_status"]
            template_vars["availability_desc"] = self.status_mappings["availability_status"].get(status, status)
        
        # 丢包率格式化
        if "packet_loss_rate" in template_vars:
            rate = template_vars["packet_loss_rate"]
            template_vars["packet_loss"] = f"{rate * 100:.1f}"
        
        # 端口列表格式化
        if "problem_ports_list" in template_vars:
            ports = template_vars["problem_ports_list"]
            template_vars["port_count"] = len(ports) if isinstance(ports, list) else 0
            template_vars["port_list"] = ", ".join(ports) if isinstance(ports, list) else str(ports)
    
    def _generate_next_step_params(self, key_data: Dict[str, Any], 
                                  rule: Dict, request_params: Dict[str, Any] = None) -> Dict[str, Any]:
        """生成下一步参数"""
        next_params = {}
        param_mapping = rule.get("next_params", {})
        
        for param_name, source_field in param_mapping.items():
            if source_field in key_data:
                next_params[param_name] = key_data[source_field]
            elif request_params and source_field in request_params:
                next_params[param_name] = request_params[source_field]
        
        return next_params
    
    def _generate_suggestions(self, operation_type: str, key_data: Dict[str, Any], 
                            status: ResponseStatus) -> List[str]:
        """生成后续建议"""
        suggestions = []
        
        if operation_type == "dns_resolve" and status == ResponseStatus.SUCCESS:
            suggestions.append("建议进行网络连通性测试")
            if "response_time_ms" in key_data and key_data["response_time_ms"] > 1000:
                suggestions.append("DNS响应时间较长，建议检查DNS服务器")
        
        elif operation_type == "connectivity_test":
            if status == ResponseStatus.PARTIAL_SUCCESS:
                suggestions.append("建议进行路由跟踪分析")
            elif status == ResponseStatus.FAILURE:
                suggestions.append("建议检查网络基础设施和设备状态")
            else:
                suggestions.append("网络连通正常，建议检查应用层服务")
        
        elif operation_type == "device_status":
            if "health_score" in key_data:
                score = key_data["health_score"]
                if score < 60:
                    suggestions.append("设备健康度偏低，建议详细检查设备状态")
                elif score < 80:
                    suggestions.append("设备状态一般，建议监控关键指标")
        
        return suggestions
    
    def _create_error_result(self, operation_type: str, error_msg: str, 
                           raw_response: Dict[str, Any]) -> ParsedResult:
        """创建错误结果"""
        return ParsedResult(
            operation_type=operation_type,
            status=ResponseStatus.ERROR,
            business_message=f"操作执行失败: {error_msg}",
            key_data={},
            next_step_params={},
            suggestions=["建议检查网络连接和API配置"],
            raw_response=raw_response
        )


class BatchResponseParser:
    """批量响应解析器"""
    
    def __init__(self):
        self.parser = ResponseParser()
    
    def parse_batch_responses(self, responses: List[Dict[str, Any]]) -> List[ParsedResult]:
        """批量解析响应"""
        results = []
        
        for response_data in responses:
            operation_type = response_data.get("operation_type", "unknown")
            api_response = response_data.get("api_response", {})
            request_params = response_data.get("request_params", {})
            
            try:
                result = self.parser.parse_response(operation_type, api_response, request_params)
                results.append(result)
            except Exception as e:
                logger.error(f"批量解析第{len(results)+1}个响应时出错: {e}")
                error_result = self.parser._create_error_result(operation_type, str(e), api_response)
                results.append(error_result)
        
        return results
    
    def generate_summary_report(self, results: List[ParsedResult]) -> Dict[str, Any]:
        """生成汇总报告"""
        total_count = len(results)
        success_count = sum(1 for r in results if r.status == ResponseStatus.SUCCESS)
        partial_count = sum(1 for r in results if r.status == ResponseStatus.PARTIAL_SUCCESS)
        failure_count = sum(1 for r in results if r.status == ResponseStatus.FAILURE)
        error_count = sum(1 for r in results if r.status == ResponseStatus.ERROR)
        
        # 收集所有建议
        all_suggestions = []
        for result in results:
            all_suggestions.extend(result.suggestions)
        
        # 收集下一步参数
        next_step_params = {}
        for result in results:
            next_step_params.update(result.next_step_params)
        
        return {
            "summary": {
                "total_operations": total_count,
                "success_count": success_count,
                "partial_success_count": partial_count,
                "failure_count": failure_count,
                "error_count": error_count,
                "success_rate": f"{(success_count/total_count*100):.1f}%" if total_count > 0 else "0%"
            },
            "consolidated_suggestions": list(set(all_suggestions)),
            "next_step_parameters": next_step_params,
            "detailed_results": [
                {
                    "operation": result.operation_type,
                    "status": result.status.value,
                    "message": result.business_message
                }
                for result in results
            ]
        }


# 使用示例
if __name__ == "__main__":
    parser = ResponseParser()
    
    # 测试DNS解析响应
    dns_response = {
        "code": 200,
        "data": {
            "domain": "www.example.com",
            "primary_ip": "93.184.216.34",
            "resolved_ips": ["93.184.216.34", "93.184.216.35"],
            "response_time_ms": 45
        }
    }
    
    result = parser.parse_response("dns_resolve", dns_response, {"domain": "www.example.com"})
    print("DNS解析结果:")
    print(f"状态: {result.status.value}")
    print(f"业务消息: {result.business_message}")
    print(f"关键数据: {result.key_data}")
    print(f"下一步参数: {result.next_step_params}")
    print(f"建议: {result.suggestions}")