"""
LAN网络故障诊断完整流程测试
模拟真实的网络故障场景和处理流程
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

from backend.app.agents.diagnosis_agent import DiagnosisAgent
from backend.app.agents.knowledge_agent import KnowledgeAgent
from backend.app.agents.execution_agent import ExecutionAgent
from backend.app.agents.analysis_agent import AnalysisAgent
from backend.app.agents.base_agent import AgentMessage

from backend.app.services.knowledge_service import KnowledgeService
from backend.app.services.execution_service import ExecutionService
from backend.app.services.session_service import SessionService
from backend.app.services.agent_service import AgentService


class TestLANNetworkDiagnosis:
    """LAN网络故障诊断测试套件"""
    
    @pytest.fixture
    async def network_scenario_data(self):
        """网络故障场景数据"""
        return {
            "scenario_1": {
                "name": "网关故障导致外网无法访问",
                "description": "办公室内所有设备无法访问互联网，但内网通信正常",
                "affected_systems": ["OA系统外网接口", "邮件服务器", "在线会议系统"],
                "network_topology": {
                    "subnet": "192.168.1.0/24",
                    "gateway": "192.168.1.1",
                    "dns_servers": ["192.168.1.2", "8.8.8.8"],
                    "devices": {
                        "server": "192.168.1.10",
                        "workstations": ["192.168.1.100", "192.168.1.101", "192.168.1.102"],
                        "printer": "192.168.1.50"
                    }
                },
                "symptoms": {
                    "ping_gateway": "成功",
                    "ping_external": "失败",
                    "internal_communication": "正常",
                    "dns_resolution": "失败"
                }
            },
            "scenario_2": {
                "name": "交换机端口故障",
                "description": "特定区域设备网络连接异常，其他区域正常",
                "affected_systems": ["财务部门工作站", "打印服务器"],
                "network_topology": {
                    "subnet": "192.168.1.0/24",
                    "switch_ports": {
                        "port_12": "故障",
                        "port_13": "故障",
                        "others": "正常"
                    },
                    "affected_devices": ["192.168.1.120", "192.168.1.121"]
                },
                "symptoms": {
                    "link_status": "down",
                    "port_errors": "CRC错误增加",
                    "intermittent_connection": True
                }
            }
        }
    
    @pytest.fixture
    async def diagnosis_agent_with_services(self):
        """带完整服务的诊断智能体"""
        agent = DiagnosisAgent("diag_lan_001", "LAN诊断专家")
        
        # Mock服务
        agent.knowledge_service = AsyncMock(spec=KnowledgeService)
        agent.agent_service = AsyncMock(spec=AgentService)
        
        return agent
    
    @pytest.fixture
    async def knowledge_agent_with_lan_kb(self):
        """带LAN知识库的知识智能体"""
        agent = KnowledgeAgent("know_lan_001", "LAN知识专家")
        agent.knowledge_service = AsyncMock(spec=KnowledgeService)
        
        # Mock LAN故障知识库
        agent.knowledge_service.search_knowledge.return_value = {
            "results": [
                {
                    "id": "lan_kb_001",
                    "category": "network_diagnosis",
                    "title": "LAN网络故障诊断指南",
                    "content": """
                    LAN网络故障诊断步骤：
                    1. 物理层检查：网线、端口、指示灯
                    2. 数据链路层：交换机状态、端口配置
                    3. 网络层：IP配置、路由表、网关连通性
                    4. 应用层：服务可用性、DNS解析
                    """,
                    "troubleshooting_steps": [
                        {
                            "step": 1,
                            "action": "检查物理连接",
                            "commands": ["show interface status", "show cable-test"],
                            "expected_result": "端口up状态，无CRC错误"
                        },
                        {
                            "step": 2,
                            "action": "验证网络配置",
                            "commands": ["ipconfig /all", "route print"],
                            "expected_result": "IP配置正确，路由表完整"
                        },
                        {
                            "step": 3,
                            "action": "测试连通性",
                            "commands": ["ping gateway", "ping dns", "nslookup domain"],
                            "expected_result": "网关可达，DNS解析正常"
                        }
                    ]
                }
            ]
        }
        
        return agent
    
    @pytest.fixture
    async def execution_agent_with_network_apis(self):
        """带网络API的执行智能体"""
        agent = ExecutionAgent("exec_lan_001", "LAN执行专家")
        agent.execution_service = AsyncMock(spec=ExecutionService)
        
        return agent

    @pytest.mark.asyncio
    async def test_gateway_failure_diagnosis(self, network_scenario_data, diagnosis_agent_with_services, 
                                           knowledge_agent_with_lan_kb, execution_agent_with_network_apis):
        """测试网关故障诊断流程"""
        scenario = network_scenario_data["scenario_1"]
        
        # Mock执行服务响应
        execution_agent_with_network_apis.execution_service.execute_diagnostic_command.side_effect = [
            # ping gateway - 成功
            {
                "command": "ping 192.168.1.1",
                "result": {
                    "success": True,
                    "output": "PING 192.168.1.1: 4 packets transmitted, 4 received, 0% packet loss",
                    "latency": "1ms"
                }
            },
            # ping external - 失败
            {
                "command": "ping 8.8.8.8",
                "result": {
                    "success": False,
                    "output": "PING 8.8.8.8: Request timeout",
                    "error": "网络不可达"
                }
            },
            # DNS解析测试
            {
                "command": "nslookup google.com",
                "result": {
                    "success": False,
                    "output": "DNS request timed out",
                    "error": "DNS服务器无响应"
                }
            }
        ]
        
        # Mock网管系统API调用
        execution_agent_with_network_apis.execution_service.execute_http_request.side_effect = [
            # 查询网关状态
            {
                "endpoint": "/api/network/gateway/status",
                "response": {
                    "status_code": 200,
                    "data": {
                        "gateway_ip": "192.168.1.1",
                        "status": "up",
                        "uptime": "72小时",
                        "wan_interface": {
                            "status": "down",
                            "error": "ISP连接中断"
                        }
                    }
                }
            },
            # 查询路由表
            {
                "endpoint": "/api/network/routing/table",
                "response": {
                    "status_code": 200,
                    "data": {
                        "default_route": {
                            "destination": "0.0.0.0/0",
                            "gateway": "192.168.1.1",
                            "status": "active"
                        },
                        "local_routes": [
                            {"destination": "192.168.1.0/24", "interface": "LAN", "status": "active"}
                        ]
                    }
                }
            }
        ]
        
        # 1. 开始诊断流程
        diagnosis_result = await diagnosis_agent_with_services.diagnose_problem(
            scenario["description"],
            scenario["network_topology"]
        )
        
        # 2. 请求知识库支持
        knowledge_request = AgentMessage(
            sender_id="diag_lan_001",
            receiver_id="know_lan_001",
            message_type="knowledge_request",
            content={
                "query": "网关故障外网无法访问",
                "symptoms": scenario["symptoms"],
                "network_info": scenario["network_topology"]
            }
        )
        
        knowledge_response = await knowledge_agent_with_lan_kb.handle_message(knowledge_request)
        
        # 3. 执行诊断命令
        execution_request = AgentMessage(
            sender_id="diag_lan_001",
            receiver_id="exec_lan_001",
            message_type="execution_request",
            content={
                "diagnostic_commands": [
                    "ping 192.168.1.1",
                    "ping 8.8.8.8",
                    "nslookup google.com"
                ],
                "api_calls": [
                    {"endpoint": "/api/network/gateway/status", "method": "GET"},
                    {"endpoint": "/api/network/routing/table", "method": "GET"}
                ]
            }
        )
        
        execution_response = await execution_agent_with_network_apis.handle_message(execution_request)
        
        # 验证诊断结果
        assert diagnosis_result["problem_type"] == "network"
        assert "gateway" in diagnosis_result["suspected_components"]
        
        # 验证知识库响应
        assert knowledge_response["status"] == "success"
        assert len(knowledge_response["knowledge_results"]) > 0
        
        # 验证执行结果
        assert execution_response["status"] == "success"
        assert "diagnostic_results" in execution_response
        assert "api_results" in execution_response
        
        # 验证诊断结论
        diagnostic_data = execution_response["diagnostic_results"]
        gateway_ping = next(cmd for cmd in diagnostic_data if "192.168.1.1" in cmd["command"])
        external_ping = next(cmd for cmd in diagnostic_data if "8.8.8.8" in cmd["command"])
        
        assert gateway_ping["result"]["success"] is True
        assert external_ping["result"]["success"] is False
        
        # 验证根因分析
        api_data = execution_response["api_results"]
        gateway_status = next(api for api in api_data if "gateway/status" in api["endpoint"])
        
        assert gateway_status["response"]["data"]["wan_interface"]["status"] == "down"

    @pytest.mark.asyncio
    async def test_switch_port_failure_diagnosis(self, network_scenario_data, diagnosis_agent_with_services,
                                                execution_agent_with_network_apis):
        """测试交换机端口故障诊断"""
        scenario = network_scenario_data["scenario_2"]
        
        # Mock交换机管理API响应
        execution_agent_with_network_apis.execution_service.execute_http_request.side_effect = [
            # 查询交换机端口状态
            {
                "endpoint": "/api/switch/port/status",
                "response": {
                    "status_code": 200,
                    "data": {
                        "ports": [
                            {"port": 12, "status": "down", "admin_status": "up", "errors": {"crc": 145, "collisions": 23}},
                            {"port": 13, "status": "down", "admin_status": "up", "errors": {"crc": 89, "collisions": 15}},
                            {"port": 14, "status": "up", "admin_status": "up", "errors": {"crc": 0, "collisions": 0}}
                        ]
                    }
                }
            },
            # 端口详细统计
            {
                "endpoint": "/api/switch/port/statistics",
                "response": {
                    "status_code": 200,
                    "data": {
                        "port_12": {
                            "rx_packets": 0,
                            "tx_packets": 0,
                            "link_up_time": "0",
                            "last_change": "2小时前"
                        },
                        "port_13": {
                            "rx_packets": 0,
                            "tx_packets": 0,
                            "link_up_time": "0",
                            "last_change": "2小时前"
                        }
                    }
                }
            }
        ]
        
        # Mock设备连通性测试
        execution_agent_with_network_apis.execution_service.execute_diagnostic_command.side_effect = [
            # ping affected device 1
            {
                "command": "ping 192.168.1.120",
                "result": {
                    "success": False,
                    "output": "PING 192.168.1.120: Request timeout",
                    "error": "目标主机不可达"
                }
            },
            # ping affected device 2
            {
                "command": "ping 192.168.1.121",
                "result": {
                    "success": False,
                    "output": "PING 192.168.1.121: Request timeout",
                    "error": "目标主机不可达"
                }
            },
            # ping normal device
            {
                "command": "ping 192.168.1.100",
                "result": {
                    "success": True,
                    "output": "PING 192.168.1.100: 4 packets transmitted, 4 received, 0% packet loss",
                    "latency": "1ms"
                }
            }
        ]
        
        # 开始诊断
        diagnosis_result = await diagnosis_agent_with_services.diagnose_problem(
            scenario["description"],
            scenario["network_topology"]
        )
        
        # 执行网络设备检查
        execution_request = AgentMessage(
            sender_id="diag_lan_001",
            receiver_id="exec_lan_001",
            message_type="execution_request",
            content={
                "diagnostic_commands": [
                    "ping 192.168.1.120",
                    "ping 192.168.1.121",
                    "ping 192.168.1.100"
                ],
                "api_calls": [
                    {"endpoint": "/api/switch/port/status", "method": "GET"},
                    {"endpoint": "/api/switch/port/statistics", "method": "GET"}
                ]
            }
        )
        
        execution_response = await execution_agent_with_network_apis.handle_message(execution_request)
        
        # 验证诊断结果
        assert diagnosis_result["problem_type"] == "network"
        assert execution_response["status"] == "success"
        
        # 验证端口故障检测
        api_results = execution_response["api_results"]
        port_status = next(api for api in api_results if "port/status" in api["endpoint"])
        
        failed_ports = [
            port for port in port_status["response"]["data"]["ports"]
            if port["status"] == "down" and port["admin_status"] == "up"
        ]
        
        assert len(failed_ports) == 2
        assert all(port["errors"]["crc"] > 0 for port in failed_ports)

    @pytest.mark.asyncio
    async def test_comprehensive_lan_health_check(self, diagnosis_agent_with_services, 
                                                 execution_agent_with_network_apis):
        """测试综合LAN健康检查"""
        # 准备健康检查配置
        health_check_config = {
            "check_categories": [
                "physical_layer",
                "data_link_layer", 
                "network_layer",
                "application_layer"
            ],
            "critical_devices": [
                {"ip": "192.168.1.1", "type": "gateway"},
                {"ip": "192.168.1.2", "type": "dns_server"},
                {"ip": "192.168.1.10", "type": "file_server"},
                {"ip": "192.168.1.20", "type": "print_server"}
            ],
            "network_segments": [
                {"subnet": "192.168.1.0/24", "vlan": 1, "name": "办公网络"}
            ]
        }
        
        # Mock综合检查API响应
        execution_agent_with_network_apis.execution_service.execute_http_request.side_effect = [
            # 网络拓扑状态
            {
                "endpoint": "/api/network/topology",
                "response": {
                    "status_code": 200,
                    "data": {
                        "devices": [
                            {"ip": "192.168.1.1", "type": "router", "status": "online", "uptime": "30天"},
                            {"ip": "192.168.1.2", "type": "switch", "status": "online", "uptime": "25天"},
                            {"ip": "192.168.1.10", "type": "server", "status": "online", "uptime": "15天"}
                        ],
                        "links": [
                            {"from": "192.168.1.1", "to": "192.168.1.2", "status": "up", "utilization": "25%"},
                            {"from": "192.168.1.2", "to": "192.168.1.10", "status": "up", "utilization": "45%"}
                        ]
                    }
                }
            },
            # 性能指标
            {
                "endpoint": "/api/network/performance",
                "response": {
                    "status_code": 200,
                    "data": {
                        "bandwidth_utilization": {
                            "average": "35%",
                            "peak": "78%",
                            "current": "42%"
                        },
                        "latency_metrics": {
                            "internal": "1.2ms",
                            "gateway": "2.1ms",
                            "external": "15.3ms"
                        },
                        "packet_loss": {
                            "internal": "0.01%",
                            "external": "0.05%"
                        }
                    }
                }
            },
            # 安全状态
            {
                "endpoint": "/api/network/security",
                "response": {
                    "status_code": 200,
                    "data": {
                        "firewall_status": "enabled",
                        "intrusion_detection": "active",
                        "recent_threats": [],
                        "access_control": {
                            "unauthorized_attempts": 0,
                            "blocked_ips": []
                        }
                    }
                }
            }
        ]
        
        # Mock设备ping测试
        execution_agent_with_network_apis.execution_service.execute_diagnostic_command.side_effect = [
            {"command": "ping 192.168.1.1", "result": {"success": True, "latency": "1ms"}},
            {"command": "ping 192.168.1.2", "result": {"success": True, "latency": "1ms"}},
            {"command": "ping 192.168.1.10", "result": {"success": True, "latency": "2ms"}},
            {"command": "ping 192.168.1.20", "result": {"success": True, "latency": "3ms"}}
        ]
        
        # 执行综合健康检查
        health_check_request = AgentMessage(
            sender_id="diag_lan_001",
            receiver_id="exec_lan_001",
            message_type="health_check_request",
            content={
                "check_config": health_check_config,
                "api_calls": [
                    {"endpoint": "/api/network/topology", "method": "GET"},
                    {"endpoint": "/api/network/performance", "method": "GET"},
                    {"endpoint": "/api/network/security", "method": "GET"}
                ],
                "connectivity_tests": [
                    f"ping {device['ip']}" for device in health_check_config["critical_devices"]
                ]
            }
        )
        
        health_check_response = await execution_agent_with_network_apis.handle_message(health_check_request)
        
        # 验证健康检查结果
        assert health_check_response["status"] == "success"
        assert "api_results" in health_check_response
        assert "diagnostic_results" in health_check_response
        
        # 验证设备连通性
        ping_results = health_check_response["diagnostic_results"]
        successful_pings = [result for result in ping_results if result["result"]["success"]]
        assert len(successful_pings) == 4
        
        # 验证网络性能
        api_results = health_check_response["api_results"]
        performance_data = next(api for api in api_results if "performance" in api["endpoint"])
        
        bandwidth_util = int(performance_data["response"]["data"]["bandwidth_utilization"]["current"].rstrip('%'))
        assert bandwidth_util < 80  # 带宽利用率正常
        
        # 验证安全状态
        security_data = next(api for api in api_results if "security" in api["endpoint"])
        assert security_data["response"]["data"]["firewall_status"] == "enabled"
        assert len(security_data["response"]["data"]["recent_threats"]) == 0

    @pytest.mark.asyncio
    async def test_network_recovery_procedures(self, diagnosis_agent_with_services,
                                             execution_agent_with_network_apis):
        """测试网络恢复程序"""
        # 模拟故障恢复场景
        recovery_scenario = {
            "failure_type": "gateway_connectivity",
            "symptoms": "外网无法访问，内网正常",
            "recovery_steps": [
                "重启网关设备",
                "检查ISP连接",
                "验证路由配置",
                "测试外网连通性"
            ]
        }
        
        # Mock恢复操作API
        execution_agent_with_network_apis.execution_service.execute_http_request.side_effect = [
            # 重启网关
            {
                "endpoint": "/api/network/gateway/restart",
                "response": {
                    "status_code": 200,
                    "data": {
                        "action": "restart_initiated",
                        "estimated_downtime": "2分钟",
                        "restart_id": "restart_001"
                    }
                }
            },
            # 检查重启状态
            {
                "endpoint": "/api/network/gateway/restart/status/restart_001",
                "response": {
                    "status_code": 200,
                    "data": {
                        "status": "completed",
                        "uptime": "30秒",
                        "wan_interface": "up",
                        "lan_interface": "up"
                    }
                }
            },
            # 验证连接恢复
            {
                "endpoint": "/api/network/connectivity/test",
                "response": {
                    "status_code": 200,
                    "data": {
                        "internal_connectivity": "正常",
                        "external_connectivity": "正常",
                        "dns_resolution": "正常",
                        "test_timestamp": datetime.now().isoformat()
                    }
                }
            }
        ]
        
        # Mock连通性验证命令
        execution_agent_with_network_apis.execution_service.execute_diagnostic_command.side_effect = [
            # 恢复前测试
            {"command": "ping 8.8.8.8", "result": {"success": False, "error": "网络不可达"}},
            # 恢复后测试
            {"command": "ping 8.8.8.8", "result": {"success": True, "latency": "20ms"}},
            {"command": "nslookup google.com", "result": {"success": True, "resolved_ip": "142.250.191.14"}}
        ]
        
        # 执行恢复程序
        recovery_request = AgentMessage(
            sender_id="diag_lan_001",
            receiver_id="exec_lan_001",
            message_type="recovery_request",
            content={
                "recovery_plan": recovery_scenario["recovery_steps"],
                "api_calls": [
                    {"endpoint": "/api/network/gateway/restart", "method": "POST"},
                    {"endpoint": "/api/network/gateway/restart/status/restart_001", "method": "GET"},
                    {"endpoint": "/api/network/connectivity/test", "method": "GET"}
                ],
                "verification_commands": [
                    "ping 8.8.8.8",
                    "nslookup google.com"
                ]
            }
        )
        
        recovery_response = await execution_agent_with_network_apis.handle_message(recovery_request)
        
        # 验证恢复结果
        assert recovery_response["status"] == "success"
        assert "recovery_results" in recovery_response
        
        # 验证API调用结果
        api_results = recovery_response["api_results"]
        restart_result = next(api for api in api_results if "restart" in api["endpoint"] and api["endpoint"].endswith("restart"))
        
        assert restart_result["response"]["data"]["action"] == "restart_initiated"
        
        # 验证连通性恢复
        connectivity_test = next(api for api in api_results if "connectivity/test" in api["endpoint"])
        assert connectivity_test["response"]["data"]["external_connectivity"] == "正常"
        
        # 验证命令执行结果
        diagnostic_results = recovery_response["diagnostic_results"]
        final_ping = diagnostic_results[-2]  # 倒数第二个是最终ping测试
        final_nslookup = diagnostic_results[-1]  # 最后一个是DNS测试
        
        assert final_ping["result"]["success"] is True
        assert final_nslookup["result"]["success"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])