"""
端到端测试套件 - 文本到接口转换系统完整流程验证

本测试套件验证从文本建议到API调用再到结果解析的完整流程，
确保系统各组件协作正常工作。
"""

import pytest
import asyncio
import json
import time
from typing import Dict, List, Any
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.agents.interface_inference_agent import InterfaceInferenceAgent
from backend.services.response_parser import ResponseParser, BatchResponseParser


class MockNetworkClient:
    """模拟网络客户端 - 用于测试API调用"""
    
    def __init__(self, base_url: str = "http://localhost:8003"):
        self.base_url = base_url
        self.call_history = []
    
    async def make_api_call(self, method: str, endpoint: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """模拟API调用"""
        call_record = {
            "method": method,
            "endpoint": endpoint,
            "parameters": parameters,
            "timestamp": time.time()
        }
        self.call_history.append(call_record)
        
        # 模拟API响应
        return self._generate_mock_response(endpoint, parameters)
    
    def _generate_mock_response(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """生成模拟API响应"""
        
        if "/dns/resolve" in endpoint:
            domain = params.get("domain", "example.com")
            primary_ip = f"93.184.216.{hash(domain) % 100 + 34}"
            return {
                "code": 200,
                "message": "DNS resolution completed",
                "data": {
                    "domain": domain,
                    "primary_ip": primary_ip,
                    "resolved_ips": [primary_ip, f"93.184.216.{hash(domain) % 100 + 35}"],
                    "response_time_ms": 45
                }
            }
        
        elif "/connectivity/ping" in endpoint:
            target = params.get("target", "192.168.1.1")
            if target.endswith(".100"):
                status = "unreachable"
                loss_rate = 1.0
            else:
                status = "fully_reachable"
                loss_rate = 0.02
            
            return {
                "code": 200,
                "message": "Ping test completed",
                "data": {
                    "target": target,
                    "connectivity_status": status,
                    "packet_loss_rate": loss_rate,
                    "avg_rtt": 12.5 if loss_rate < 0.5 else None
                }
            }
        
        elif "/connectivity/http-check" in endpoint:
            url = params.get("url", "http://example.com")
            return {
                "code": 200,
                "message": "HTTP check completed",
                "data": {
                    "url": url,
                    "status_code": 200,
                    "availability_status": "available",
                    "response_time_ms": 350
                }
            }
        
        elif "/devices/" in endpoint and "/status" in endpoint:
            device_id = endpoint.split("/devices/")[1].split("/")[0]
            return {
                "code": 200,
                "message": "Device status retrieved",
                "data": {
                    "device_id": device_id,
                    "health_score": 85,
                    "cpu_usage": 45.2,
                    "memory_usage": 67.8
                }
            }
        
        # 默认响应
        return {
            "code": 200,
            "message": "success",
            "data": {"mock_response": True}
        }


class EndToEndTestSuite:
    """端到端测试套件"""
    
    def __init__(self):
        self.inference_agent = InterfaceInferenceAgent()
        self.response_parser = ResponseParser()
        self.batch_parser = BatchResponseParser()
        self.network_client = MockNetworkClient()
        self.test_results = []
    
    async def run_single_step_test(self, test_name: str, text_suggestion: str, 
                                  user_input: str, expected_operation: str) -> Dict[str, Any]:
        """执行单步测试"""
        print(f"\n{'='*60}")
        print(f"测试: {test_name}")
        print(f"文本建议: {text_suggestion}")
        print(f"用户输入: {user_input}")
        print(f"{'='*60}")
        
        test_result = {
            "test_name": test_name,
            "text_suggestion": text_suggestion,
            "user_input": user_input,
            "expected_operation": expected_operation,
            "success": False,
            "steps": [],
            "errors": []
        }
        
        try:
            # 步骤1: 文本分析和接口推理
            print("步骤1: 文本分析和接口推理...")
            api_config = self.inference_agent.process_text_suggestion(
                text_suggestion, user_input
            )
            
            step1_result = {
                "step": "text_to_interface",
                "operation_type": api_config["operation_type"],
                "confidence": api_config["confidence"],
                "api_endpoint": api_config["api_call"]["endpoint"],
                "parameters": api_config["api_call"]["parameters"]
            }
            test_result["steps"].append(step1_result)
            
            print(f"  ✓ 识别操作类型: {api_config['operation_type']}")
            print(f"  ✓ 置信度: {api_config['confidence']:.2f}")
            print(f"  ✓ API端点: {api_config['api_call']['endpoint']}")
            print(f"  ✓ 参数: {api_config['api_call']['parameters']}")
            
            # 验证操作类型是否正确
            if api_config["operation_type"] != expected_operation:
                test_result["errors"].append(f"操作类型不匹配: 期望{expected_operation}, 实际{api_config['operation_type']}")
            
            # 步骤2: 执行API调用
            print("\n步骤2: 执行API调用...")
            api_response = await self.network_client.make_api_call(
                api_config["api_call"]["method"],
                api_config["api_call"]["endpoint"],
                api_config["api_call"]["parameters"]
            )
            
            step2_result = {
                "step": "api_call",
                "endpoint_called": api_config["api_call"]["endpoint"],
                "response_code": api_response.get("code"),
                "response_data": api_response.get("data", {})
            }
            test_result["steps"].append(step2_result)
            
            print(f"  ✓ API调用完成")
            print(f"  ✓ 响应状态: {api_response.get('code')}")
            print(f"  ✓ 响应数据: {len(api_response.get('data', {}))}个字段")
            
            # 步骤3: 结果解析
            print("\n步骤3: 结果解析...")
            parsed_result = self.response_parser.parse_response(
                api_config["operation_type"],
                api_response,
                api_config["api_call"]["parameters"]
            )
            
            step3_result = {
                "step": "response_parsing",
                "status": parsed_result.status.value,
                "business_message": parsed_result.business_message,
                "key_data": parsed_result.key_data,
                "next_step_params": parsed_result.next_step_params,
                "suggestions": parsed_result.suggestions
            }
            test_result["steps"].append(step3_result)
            
            print(f"  ✓ 解析状态: {parsed_result.status.value}")
            print(f"  ✓ 业务消息: {parsed_result.business_message}")
            print(f"  ✓ 关键数据: {len(parsed_result.key_data)}项")
            print(f"  ✓ 下一步参数: {len(parsed_result.next_step_params)}项")
            print(f"  ✓ 建议: {len(parsed_result.suggestions)}条")
            
            # 验证解析结果
            if parsed_result.status.value in ["success", "partial_success"]:
                test_result["success"] = True
            else:
                test_result["errors"].append(f"解析状态异常: {parsed_result.status.value}")
            
            print(f"\n测试结果: {'✅ 成功' if test_result['success'] else '❌ 失败'}")
            
        except Exception as e:
            test_result["errors"].append(f"测试执行异常: {str(e)}")
            print(f"\n❌ 测试执行异常: {e}")
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_cascading_test(self, test_name: str, suggestions: List[str], 
                               user_input: str) -> Dict[str, Any]:
        """执行级联测试 - 多步骤连续执行"""
        print(f"\n{'='*60}")
        print(f"级联测试: {test_name}")
        print(f"用户输入: {user_input}")
        print(f"步骤数量: {len(suggestions)}")
        print(f"{'='*60}")
        
        test_result = {
            "test_name": test_name,
            "user_input": user_input,
            "total_steps": len(suggestions),
            "completed_steps": 0,
            "success": False,
            "cascading_steps": [],
            "errors": []
        }
        
        previous_results = []
        
        try:
            for i, suggestion in enumerate(suggestions, 1):
                print(f"\n--- 级联步骤 {i}/{len(suggestions)} ---")
                print(f"文本建议: {suggestion}")
                
                # 执行单步
                api_config = self.inference_agent.process_text_suggestion(
                    suggestion, user_input, previous_results=previous_results
                )
                
                # 模拟API调用
                api_response = await self.network_client.make_api_call(
                    api_config["api_call"]["method"],
                    api_config["api_call"]["endpoint"],
                    api_config["api_call"]["parameters"]
                )
                
                # 解析结果
                parsed_result = self.response_parser.parse_response(
                    api_config["operation_type"],
                    api_response,
                    api_config["api_call"]["parameters"]
                )
                
                step_result = {
                    "step_number": i,
                    "suggestion": suggestion,
                    "operation_type": api_config["operation_type"],
                    "api_endpoint": api_config["api_call"]["endpoint"],
                    "parsed_status": parsed_result.status.value,
                    "business_message": parsed_result.business_message,
                    "next_step_params": parsed_result.next_step_params
                }
                
                test_result["cascading_steps"].append(step_result)
                test_result["completed_steps"] += 1
                
                # 将结果添加到历史中，供下一步使用
                previous_results.append(parsed_result.key_data)
                
                print(f"  ✓ 操作类型: {api_config['operation_type']}")
                print(f"  ✓ 执行状态: {parsed_result.status.value}")
                print(f"  ✓ 传递参数: {len(parsed_result.next_step_params)}项")
            
            # 检查级联执行完整性
            if test_result["completed_steps"] == test_result["total_steps"]:
                test_result["success"] = True
                print(f"\n✅ 级联测试完成: 成功执行{test_result['completed_steps']}个步骤")
            else:
                test_result["errors"].append("级联执行未完成")
                print(f"\n❌ 级联测试失败: 仅完成{test_result['completed_steps']}/{test_result['total_steps']}步骤")
        
        except Exception as e:
            test_result["errors"].append(f"级联测试异常: {str(e)}")
            print(f"\n❌ 级联测试异常: {e}")
        
        self.test_results.append(test_result)
        return test_result
    
    def generate_test_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        total_tests = len(self.test_results)
        successful_tests = sum(1 for t in self.test_results if t["success"])
        
        report = {
            "test_summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": total_tests - successful_tests,
                "success_rate": f"{(successful_tests/total_tests*100):.1f}%" if total_tests > 0 else "0%"
            },
            "detailed_results": self.test_results,
            "api_call_history": self.network_client.call_history,
            "timestamp": time.time()
        }
        
        return report


# 具体测试用例
@pytest.mark.asyncio
async def test_dns_resolution_flow():
    """测试DNS解析完整流程"""
    suite = EndToEndTestSuite()
    
    result = await suite.run_single_step_test(
        test_name="DNS解析流程测试",
        text_suggestion="查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
        user_input="我的网站www.example.com无法访问",
        expected_operation="dns_resolve"
    )
    
    assert result["success"], f"DNS解析测试失败: {result['errors']}"
    assert len(result["steps"]) == 3, "应该包含3个步骤"


@pytest.mark.asyncio 
async def test_connectivity_flow():
    """测试连通性检查流程"""
    suite = EndToEndTestSuite()
    
    result = await suite.run_single_step_test(
        test_name="连通性检查流程测试",
        text_suggestion="测试与网站服务器的网络连通性，检查数据包传输情况",
        user_input="ping 93.184.216.34",
        expected_operation="connectivity_test"
    )
    
    assert result["success"], f"连通性测试失败: {result['errors']}"


@pytest.mark.asyncio
async def test_website_diagnosis_cascading():
    """测试网站故障诊断级联流程"""
    suite = EndToEndTestSuite()
    
    suggestions = [
        "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
        "测试与网站服务器的网络连通性，检查数据包传输情况", 
        "验证网站的HTTP服务是否正常响应，检查Web服务器状态"
    ]
    
    result = await suite.run_cascading_test(
        test_name="网站故障诊断级联流程",
        suggestions=suggestions,
        user_input="我的网站www.company.com无法访问"
    )
    
    assert result["success"], f"级联测试失败: {result['errors']}"
    assert result["completed_steps"] == 3, "应该完成3个级联步骤"


@pytest.mark.asyncio
async def test_device_status_flow():
    """测试设备状态检查流程"""
    suite = EndToEndTestSuite()
    
    result = await suite.run_single_step_test(
        test_name="设备状态检查流程",
        text_suggestion="检查网络设备的运行状态和健康指标，识别设备级故障",
        user_input="检查交换机SW-001的状态",
        expected_operation="device_status"
    )
    
    assert result["success"], f"设备状态测试失败: {result['errors']}"


# 主测试运行函数
async def main():
    """主测试入口"""
    print("开始执行文本到接口转换系统端到端测试")
    print("="*80)
    
    suite = EndToEndTestSuite()
    
    # 执行单项测试
    await suite.run_single_step_test(
        "DNS解析测试",
        "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
        "www.example.com无法访问",
        "dns_resolve"
    )
    
    await suite.run_single_step_test(
        "连通性测试",
        "测试与网站服务器的网络连通性，检查数据包传输情况",
        "ping 93.184.216.34",
        "connectivity_test"
    )
    
    await suite.run_single_step_test(
        "HTTP服务检查", 
        "验证网站的HTTP服务是否正常响应，检查Web服务器状态",
        "检查http://www.example.com",
        "http_check"
    )
    
    await suite.run_single_step_test(
        "设备状态检查",
        "检查网络设备的运行状态和健康指标，识别设备级故障",
        "查看交换机SW-001状态",
        "device_status"
    )
    
    # 执行级联测试
    suggestions = [
        "查询网站域名的DNS解析记录",
        "测试与目标服务器的网络连通性",
        "验证Web服务的可用性和响应状态"
    ]
    
    await suite.run_cascading_test(
        "完整网站诊断流程",
        suggestions,
        "网站www.company.com访问异常"
    )
    
    # 生成测试报告
    report = suite.generate_test_report()
    
    print("\n" + "="*80)
    print("测试报告")
    print("="*80)
    print(f"总测试数: {report['test_summary']['total_tests']}")
    print(f"成功数: {report['test_summary']['successful_tests']}")
    print(f"失败数: {report['test_summary']['failed_tests']}")
    print(f"成功率: {report['test_summary']['success_rate']}")
    print(f"API调用次数: {len(report['api_call_history'])}")
    
    # 保存详细报告
    with open("/data/workspace/AIOperation/tests/test_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print("\n✅ 端到端测试完成，详细报告已保存到 tests/test_report.json")
    
    return report


if __name__ == "__main__":
    asyncio.run(main())