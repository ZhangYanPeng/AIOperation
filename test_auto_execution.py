#!/usr/bin/env python3
"""
自动化处置功能端到端测试
验证智能运维系统的自动处置流程
"""
import asyncio
import json
import time
import subprocess
import sys
import os
from typing import Dict, List, Any, Optional
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from agents.execution_agent import ExecutionAgent
from agents.diagnosis_agent import DiagnosisAgent
from agents.coordinator import Coordinator
from app.services.knowledge.interface_knowledge_service import get_interface_knowledge_service


class AutoExecutionTestSuite:
    """自动化执行测试套件"""
    
    def __init__(self):
        self.mock_service_process = None
        self.test_results = []
        
    async def setup(self):
        """测试环境设置"""
        print("🔧 设置测试环境...")
        
        # 启动模拟网管系统
        await self.start_mock_service()
        
        # 初始化智能体
        self.execution_agent = ExecutionAgent()
        self.coordinator = Coordinator()
        
        # 初始化知识库服务
        self.interface_service = await get_interface_knowledge_service()
        
        print("✅ 测试环境设置完成")
    
    async def teardown(self):
        """清理测试环境"""
        print("🧹 清理测试环境...")
        
        if self.mock_service_process:
            self.mock_service_process.terminate()
            self.mock_service_process.wait()
        
        print("✅ 测试环境清理完成")
    
    async def start_mock_service(self):
        """启动模拟网管服务"""
        try:
            print("🚀 启动模拟网管系统...")
            
            # 检查是否已有服务在运行
            import requests
            try:
                response = requests.get("http://localhost:8080/", timeout=2)
                if response.status_code == 200:
                    print("✅ 检测到模拟网管系统已在运行")
                    return
            except requests.RequestException:
                pass
            
            # 启动新的服务
            script_path = Path(__file__).parent / "mock_services" / "network_manager.py"
            
            self.mock_service_process = subprocess.Popen([
                sys.executable, "-m", "uvicorn",
                "mock_services.network_manager:app",
                "--host", "0.0.0.0",
                "--port", "8080"
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # 等待服务启动
            await self.wait_for_service("http://localhost:8080/", timeout=30)
            print("✅ 模拟网管系统启动成功")
            
        except Exception as e:
            print(f"❌ 启动模拟网管系统失败: {e}")
            raise
    
    async def wait_for_service(self, url: str, timeout: int = 30):
        """等待服务启动"""
        import aiohttp
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                        if response.status == 200:
                            return
            except:
                pass
            
            await asyncio.sleep(1)
        
        raise TimeoutError(f"Service at {url} did not start within {timeout} seconds")
    
    async def run_all_tests(self):
        """运行所有测试案例"""
        print("🧪 开始执行自动化测试...")
        
        test_cases = [
            ("交换机端口故障自动排查", self.test_port_fault_scenario),
            ("网络连通性问题诊断", self.test_connectivity_scenario),
            ("设备状态监控检查", self.test_device_monitoring_scenario),
            ("批量接口调用测试", self.test_batch_execution),
            ("参数生成准确性测试", self.test_parameter_generation)
        ]
        
        for test_name, test_func in test_cases:
            print(f"\n📋 执行测试: {test_name}")
            try:
                start_time = time.time()
                result = await test_func()
                duration = time.time() - start_time
                
                result.update({
                    "test_name": test_name,
                    "duration_seconds": round(duration, 2),
                    "status": "PASSED" if result.get("success", False) else "FAILED"
                })
                
                self.test_results.append(result)
                
                if result["status"] == "PASSED":
                    print(f"✅ {test_name} - 通过 ({duration:.2f}s)")
                else:
                    print(f"❌ {test_name} - 失败: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"❌ {test_name} - 异常: {str(e)}")
                self.test_results.append({
                    "test_name": test_name,
                    "status": "ERROR",
                    "error": str(e),
                    "duration_seconds": 0
                })
        
        # 生成测试报告
        await self.generate_test_report()
    
    async def test_port_fault_scenario(self) -> Dict[str, Any]:
        """测试场景1: 交换机端口故障自动排查"""
        
        # 模拟故障描述
        problem_context = {
            "problem_description": "192.168.1.100这台服务器无法访问网络，怀疑是交换机端口问题",
            "user_id": "test_user",
            "session_id": "test_session_001"
        }
        
        # 定义期望的处置步骤
        expected_steps = [
            {
                "step_id": "step_1",
                "description": "网络连通性测试",
                "action_type": "auto_execution",
                "action_info": {
                    "interface_name": "网络连通性测试",
                    "parameters": {
                        "target": "192.168.1.100"
                    }
                }
            },
            {
                "step_id": "step_2", 
                "description": "查询设备端口状态",
                "action_type": "auto_execution",
                "action_info": {
                    "interface_name": "端口状态查询",
                    "parameters": {
                        "device_id": "SW-001",
                        "status": "down"
                    }
                }
            },
            {
                "step_id": "step_3",
                "description": "重启故障端口",
                "action_type": "auto_execution", 
                "action_info": {
                    "interface_name": "端口配置",
                    "parameters": {
                        "device_id": "SW-001",
                        "port_id": "Gi0/15",
                        "admin_status": "down"
                    }
                }
            },
            {
                "step_id": "step_4",
                "description": "启用端口",
                "action_type": "auto_execution",
                "action_info": {
                    "interface_name": "端口配置", 
                    "parameters": {
                        "device_id": "SW-001",
                        "port_id": "Gi0/15",
                        "admin_status": "up"
                    }
                }
            },
            {
                "step_id": "step_5",
                "description": "验证连通性恢复",
                "action_type": "auto_execution",
                "action_info": {
                    "interface_name": "网络连通性测试",
                    "parameters": {
                        "target": "192.168.1.100"
                    }
                }
            }
        ]
        
        # 执行自动化处置
        execution_results = []
        
        for step in expected_steps:
            result = await self.execution_agent._execute_step(step, problem_context)
            execution_results.append(result)
            
            # 检查执行结果
            if result.get("status") != "success":
                return {
                    "success": False,
                    "error": f"步骤 {step['step_id']} 执行失败: {result.get('error')}",
                    "step_results": execution_results
                }
        
        # 验证最终结果
        final_result = execution_results[-1]
        extracted_data = final_result.get("extracted_data", {})
        
        # 检查连通性是否恢复
        connectivity_recovered = False
        if "primary_metrics" in extracted_data:
            packet_loss = extracted_data["primary_metrics"].get("packet_loss", "100%")
            if packet_loss != "100%":
                connectivity_recovered = True
        
        return {
            "success": connectivity_recovered,
            "message": "端口故障自动排查完成" if connectivity_recovered else "连通性未恢复",
            "step_results": execution_results,
            "connectivity_recovered": connectivity_recovered,
            "total_steps": len(expected_steps),
            "successful_steps": sum(1 for r in execution_results if r.get("status") == "success")
        }
    
    async def test_connectivity_scenario(self) -> Dict[str, Any]:
        """测试场景2: 网络连通性问题诊断"""
        
        problem_context = {
            "problem_description": "无法ping通192.168.1.100，请检查网络连接",
            "user_id": "test_user",
            "session_id": "test_session_002"
        }
        
        # 执行连通性测试
        ping_step = {
            "step_id": "ping_test",
            "description": "执行ping测试",
            "action_type": "auto_execution",
            "action_info": {
                "interface_name": "网络连通性测试",
                "parameters": {
                    "target": "192.168.1.100",
                    "count": 5
                }
            }
        }
        
        result = await self.execution_agent._execute_step(ping_step, problem_context)
        
        # 验证结果
        success = result.get("status") == "success"
        extracted_data = result.get("extracted_data", {})
        
        return {
            "success": success,
            "message": "连通性测试完成",
            "ping_result": result,
            "packet_loss": extracted_data.get("primary_metrics", {}).get("packet_loss"),
            "response_time": result.get("response_time_ms", 0)
        }
    
    async def test_device_monitoring_scenario(self) -> Dict[str, Any]:
        """测试场景3: 设备状态监控检查"""
        
        problem_context = {
            "problem_description": "检查交换机SW-001的运行状态",
            "user_id": "test_user",
            "session_id": "test_session_003"
        }
        
        # 执行设备状态查询
        device_status_step = {
            "step_id": "device_status",
            "description": "查询设备状态",
            "action_type": "auto_execution",
            "action_info": {
                "interface_name": "设备状态查询",
                "parameters": {
                    "device_id": "SW-001"
                }
            }
        }
        
        result = await self.execution_agent._execute_step(device_status_step, problem_context)
        
        # 验证结果
        success = result.get("status") == "success"
        extracted_data = result.get("extracted_data", {})
        
        return {
            "success": success,
            "message": "设备状态检查完成",
            "device_status": result,
            "health_score": extracted_data.get("primary_metrics", {}).get("health_score"),
            "cpu_usage": extracted_data.get("primary_metrics", {}).get("cpu_usage")
        }
    
    async def test_batch_execution(self) -> Dict[str, Any]:
        """测试场景4: 批量接口调用"""
        
        problem_context = {
            "problem_description": "批量检查多个网络节点的连通性",
            "user_id": "test_user",
            "session_id": "test_session_004"
        }
        
        # 定义批量执行计划
        batch_plans = [
            {
                "plan_id": "connectivity_batch",
                "steps": [
                    {
                        "step_id": "ping_1",
                        "action_type": "auto_execution",
                        "action_info": {
                            "interface_name": "网络连通性测试",
                            "parameters": {"target": "192.168.1.1"}
                        }
                    },
                    {
                        "step_id": "ping_2",
                        "action_type": "auto_execution",
                        "action_info": {
                            "interface_name": "网络连通性测试",
                            "parameters": {"target": "192.168.1.10"}
                        }
                    }
                ]
            }
        ]
        
        # 模拟批量执行请求消息
        from agents.base_agent import AgentMessage
        
        message = AgentMessage(
            sender="test_coordinator",
            receiver="execution_agent",
            content="批量执行连通性测试",
            message_type="batch_execution",
            metadata={
                "batch_plans": batch_plans,
                "context": problem_context
            }
        )
        
        # 执行批量处理
        response = await self.execution_agent._handle_batch_execution(message)
        
        # 验证结果
        batch_results = response.metadata.get("batch_results", [])
        success = len(batch_results) > 0 and all(
            any(r.get("status") == "success" for r in plan.get("results", []))
            for plan in batch_results
        )
        
        return {
            "success": success,
            "message": "批量执行测试完成",
            "batch_results": batch_results,
            "total_plans": len(batch_plans),
            "successful_plans": sum(1 for plan in batch_results if 
                                  any(r.get("status") == "success" for r in plan.get("results", [])))
        }
    
    async def test_parameter_generation(self) -> Dict[str, Any]:
        """测试场景5: 参数生成准确性"""
        
        from app.services.execution.parameter_generator import get_parameter_generator
        from app.services.knowledge.interface_parser import InterfaceSpec, Parameter, ParameterType
        
        # 创建测试接口规范
        test_spec = InterfaceSpec(
            name="测试接口",
            description="用于测试参数生成",
            path="/test/{device_id}",
            method="POST",
            parameters={
                "path": [
                    Parameter(name="device_id", type=ParameterType.STRING, required=True, description="设备ID")
                ],
                "body": [
                    Parameter(name="target", type=ParameterType.STRING, required=True, description="目标IP"),
                    Parameter(name="count", type=ParameterType.INTEGER, required=False, default=5, description="测试次数")
                ]
            }
        )
        
        # 测试上下文
        test_context = {
            "problem_description": "192.168.1.100无法访问，设备SW-001可能有问题",
            "ip_addresses": ["192.168.1.100"],
            "device_ids": ["SW-001"]
        }
        
        # 生成参数
        param_generator = get_parameter_generator()
        result = param_generator.generate_parameters(
            interface_spec=test_spec,
            context=test_context
        )
        
        # 验证参数生成结果
        success = (
            result.is_complete() and
            result.parameters.get("device_id") == "SW-001" and
            result.parameters.get("target") == "192.168.1.100" and
            result.parameters.get("count") == 5
        )
        
        return {
            "success": success,
            "message": "参数生成测试完成",
            "generated_parameters": result.parameters,
            "confidence": result.confidence,
            "missing_required": result.missing_required,
            "warnings": result.warnings
        }
    
    async def generate_test_report(self):
        """生成测试报告"""
        print("\n" + "="*80)
        print("📊 测试报告")
        print("="*80)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r["status"] == "PASSED")
        failed_tests = sum(1 for r in self.test_results if r["status"] == "FAILED")
        error_tests = sum(1 for r in self.test_results if r["status"] == "ERROR")
        
        print(f"总测试数: {total_tests}")
        print(f"通过: {passed_tests} ✅")
        print(f"失败: {failed_tests} ❌")
        print(f"错误: {error_tests} 💥")
        print(f"成功率: {(passed_tests/total_tests)*100:.1f}%")
        
        print("\n详细结果:")
        print("-"*80)
        
        for result in self.test_results:
            status_icon = {"PASSED": "✅", "FAILED": "❌", "ERROR": "💥"}[result["status"]]
            print(f"{status_icon} {result['test_name']} ({result['duration_seconds']}s)")
            
            if result["status"] != "PASSED":
                print(f"   错误: {result.get('error', 'Unknown error')}")
        
        # 保存详细报告到文件
        report_file = Path(__file__).parent / "test_results.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 详细测试报告已保存到: {report_file}")
        
        # 返回总体结果
        return passed_tests == total_tests


async def main():
    """主测试函数"""
    test_suite = AutoExecutionTestSuite()
    
    try:
        await test_suite.setup()
        success = await test_suite.run_all_tests()
        
        if success:
            print("\n🎉 所有测试通过！自动化处置功能运行正常。")
            return 0
        else:
            print("\n⚠️ 存在测试失败，请检查系统配置。")
            return 1
            
    except Exception as e:
        print(f"\n💥 测试执行过程中发生异常: {e}")
        return 1
        
    finally:
        await test_suite.teardown()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)