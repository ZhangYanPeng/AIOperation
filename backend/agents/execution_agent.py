"""
执行智能体
负责HTTP接口调用和执行结果处理
"""
from typing import Dict, List, Any, Optional, Union
import json
import asyncio
from urllib.parse import urljoin, urlparse
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.services.execution.execution_engine import get_execution_engine
from app.services.execution.http_client import EnhancedHttpClient, HttpConfig, HttpRequest, AuthType
from app.services.execution.parameter_generator import get_parameter_generator
from app.services.execution.response_processor import get_response_processor
from app.services.knowledge.interface_parser import get_interface_parser, parse_interface_document
from app.core.logging import get_logger

logger = get_logger(__name__)


class ExecutionAgent(BaseAgent):
    """执行智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="execution_agent",
            role=AgentRole.EXECUTION,
            name="执行专家",
            description="专业的接口调用和执行专家"
        )
        self.execution_engine = None
        self.http_client = None
        self.parameter_generator = get_parameter_generator()
        self.response_processor = get_response_processor()
        self.interface_parser = get_interface_parser()
        self.interface_specs = {}  # 缓存解析的接口规范
        self.default_timeout = 30
        self.max_retries = 3
        
        # 注册消息处理器
        self.register_message_handler("execution_request", self._handle_execution_request)
        self.register_message_handler("interface_call", self._handle_interface_call)
        self.register_message_handler("batch_execution", self._handle_batch_execution)
        
        # 注册任务处理器
        self.register_task_processor("call_interface", self._call_interface_task)
        self.register_task_processor("execute_command", self._execute_command_task)
    
    async def _ensure_http_client(self):
        """确保 HTTP 客户端存在"""
        if self.http_client is None:
            config = HttpConfig(
                base_url="http://localhost:8080/api/v1",
                timeout=self.default_timeout,
                max_retries=self.max_retries,
                auth_type=AuthType.BEARER,
                auth_credentials={"token": "test_token"}
            )
            self.http_client = EnhancedHttpClient(config)
            logger.info("HTTP client initialized", base_url=config.base_url)
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        await self.receive_message(message)
        
        if message.message_type == "execution_request":
            return await self._handle_execution_request(message)
        elif message.message_type == "interface_call":
            return await self._handle_interface_call(message)
        else:
            response_content = "正在准备执行..."
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="execution_response"
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_name = task.name
        
        if task_name == "call_interface":
            return await self._call_interface_task(task)
        elif task_name == "execute_command":
            return await self._execute_command_task(task)
        else:
            raise ValueError(f"Unknown task: {task_name}")
    
    async def _handle_batch_execution(self, message: AgentMessage) -> AgentMessage:
        """处理批量执行请求"""
        batch_plans = message.metadata.get("batch_plans", [])
        context = message.metadata.get("context", {})
        
        all_results = []
        
        try:
            for i, execution_plan in enumerate(batch_plans):
                plan_results = []
                for step in execution_plan.get("steps", []):
                    if step.get("action_type") == "auto_execution":
                        result = await self._execute_step(step, context)
                        plan_results.append(result)
                    elif step.get("action_type") == "manual_execution":
                        manual_instruction = await self._generate_manual_instruction(step, context)
                        result = {
                            "step_id": step.get("step_id"),
                            "status": "manual_required",
                            "instruction": manual_instruction
                        }
                        plan_results.append(result)
                
                all_results.append({
                    "plan_index": i,
                    "plan_id": execution_plan.get("plan_id", f"plan_{i}"),
                    "results": plan_results
                })
            
            total_steps = sum(len(plan["results"]) for plan in all_results)
            success_steps = sum(
                len([r for r in plan["results"] if r.get("status") == "success"])
                for plan in all_results
            )
            
            response_content = f"批量执行完成，共{len(batch_plans)}个计划，{total_steps}个步骤，{success_steps}个成功"
            response_metadata = {
                "batch_results": all_results,
                "total_plans": len(batch_plans),
                "total_steps": total_steps,
                "success_steps": success_steps
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="batch_execution_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Batch execution failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"批量执行失败: {str(e)}",
                message_type="batch_execution_response",
                metadata={"error": str(e), "success": False}
            )

    async def _handle_execution_request(self, message: AgentMessage) -> AgentMessage:
        """处理执行请求"""
        execution_plan = message.metadata.get("execution_plan", {})
        context = message.metadata.get("context", {})
        
        execution_results = []
        
        try:
            for step in execution_plan.get("steps", []):
                if step.get("action_type") == "auto_execution":
                    result = await self._execute_step(step, context)
                    execution_results.append(result)
                elif step.get("action_type") == "manual_execution":
                    manual_instruction = await self._generate_manual_instruction(step, context)
                    result = {
                        "step_id": step.get("step_id"),
                        "status": "manual_required",
                        "instruction": manual_instruction
                    }
                    execution_results.append(result)
            
            success_count = sum(1 for r in execution_results if r.get("status") == "success")
            
            response_content = f"执行完成，共{len(execution_results)}个步骤，{success_count}个成功"
            response_metadata = {
                "execution_results": execution_results,
                "success_count": success_count,
                "total_count": len(execution_results)
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="execution_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Execution request failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"执行失败: {str(e)}",
                message_type="execution_response",
                metadata={"error": str(e), "success": False}
            )
    
    async def _handle_interface_call(self, message: AgentMessage) -> AgentMessage:
        """处理单个接口调用"""
        interface_name = message.metadata.get("interface_name", "")
        parameters = message.metadata.get("parameters", {})
        context = message.metadata.get("context", {})
        
        try:
            result = await self._call_http_interface(interface_name, {"parameters": parameters}, context)
            
            if result.get("status") == "success":
                response_content = f"接口调用成功: {interface_name}"
            else:
                response_content = f"接口调用失败: {interface_name}"
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="interface_response",
                metadata={"result": result}
            )
            
        except Exception as e:
            logger.error("Interface call failed", interface_name=interface_name, error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"接口调用异常: {str(e)}",
                message_type="interface_response",
                metadata={"error": str(e), "success": False}
            )
    
    async def _execute_step(self, step: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行单个步骤"""
        step_id = step.get("step_id", "")
        action_info = step.get("action_info", {})
        interface_name = action_info.get("interface_name")
        
        try:
            if interface_name:
                result = await self._call_http_interface(interface_name, action_info, context)
                result["step_id"] = step_id
                return result
            else:
                command = action_info.get("command", "")
                if command:
                    result = await self._execute_command(command, context)
                    result["step_id"] = step_id
                    return result
                else:
                    return {
                        "step_id": step_id,
                        "status": "failed",
                        "error": "No valid action found in step"
                    }
                    
        except Exception as e:
            logger.error("Step execution failed", step_id=step_id, error=str(e))
            return {
                "step_id": step_id,
                "status": "failed",
                "error": str(e)
            }
    
    async def _call_http_interface(
        self, 
        interface_name: str, 
        action_info: Dict[str, Any], 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """调用HTTP接口 - 基于映射文档的零硬编码实现"""
        try:
            await self._ensure_http_client()
            
            logger.info(
                "🔧 [执行智能体] 开始调用HTTP接口",
                interface=interface_name
            )
            
            # 1. 获取接口规范（从知识库）
            interface_spec = await self._get_interface_spec(interface_name)
            if not interface_spec:
                return {
                    "status": "failed",
                    "error": f"未找到接口规范: {interface_name}",
                    "interface_name": interface_name
                }
            
            # 2. 从接口映射智能体获取参数（已由诊断智能体提供）
            parameters = action_info.get("parameters", {})
            
            logger.info(
                "✅ [执行智能体] 接收到参数",
                interface=interface_name,
                param_count=len(parameters)
            )
            
            # 3. 验证参数完整性
            validation_result = self._validate_parameters(interface_spec, parameters)
            if not validation_result["valid"]:
                logger.warning(
                    "⚠️ [执行智能体] 参数验证失败",
                    interface=interface_name,
                    missing=validation_result.get("missing_required", [])
                )
                return {
                    "status": "failed",
                    "error": f"缺少必需参数: {', '.join(validation_result.get('missing_required', []))}",
                    "interface_name": interface_name,
                    "missing_parameters": validation_result.get("missing_required", [])
                }
            
            # 4. 构建HTTP请求
            http_request = await self._build_http_request(interface_spec, parameters)
            
            # 5. 发送请求
            logger.info(
                "🚀 [执行智能体] 发送HTTP请求",
                method=http_request.method,
                url=http_request.url
            )
            http_response = await self.http_client.request(http_request)
            
            # 6. 处理响应
            processed_response = self.response_processor.process_response(
                http_response=http_response,
                interface_spec=interface_spec,
                context=context
            )
            
            # 7. 返回结果
            result = {
                "status": "success" if processed_response.success else "failed",
                "interface_name": interface_name,
                "http_status": http_response.status_code,
                "response_time_ms": http_response.elapsed_ms,
                "extracted_data": processed_response.extracted_data.to_dict(),
                "message": processed_response.message,
                "confidence": processed_response.confidence,
                "warnings": processed_response.warnings
            }
            
            if not processed_response.success:
                result["error"] = processed_response.message
            
            logger.info(
                "✅ [执行智能体] 接口调用完成",
                interface=interface_name,
                status=result["status"],
                response_time=http_response.elapsed_ms
            )
            
            return result
                
        except Exception as e:
            logger.error("接口调用失败", interface_name=interface_name, error=str(e))
            return {
                "status": "failed",
                "error": str(e),
                "interface_name": interface_name
            }
    
    def _validate_parameters(
        self,
        interface_spec: Dict[str, Any],
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证参数完整性"""
        missing_required = []
        
        # 获取所有参数定义
        param_specs = interface_spec.get("parameters", {})
        
        # 检查所有参数类型（path, query, body）
        for param_type in ["path", "query", "body"]:
            type_params = param_specs.get(param_type, [])
            for param_def in type_params:
                param_name = param_def.get("name")
                required = param_def.get("required", False)
                
                if required and param_name not in parameters:
                    missing_required.append(param_name)
        
        return {
            "valid": len(missing_required) == 0,
            "missing_required": missing_required
        }
    
    async def _execute_command(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行命令行命令"""
        try:
            if not self.execution_engine:
                self.execution_engine = await get_execution_engine()
            
            result = await self.execution_engine.execute_command(
                command=command,
                environment=context.get("environment", {}),
                timeout=self.default_timeout
            )
            
            return {
                "status": "success" if result.get("return_code") == 0 else "failed",
                "command": command,
                "return_code": result.get("return_code"),
                "stdout": result.get("stdout", ""),
                "stderr": result.get("stderr", "")
            }
            
        except Exception as e:
            logger.error("Command execution failed", command=command, error=str(e))
            return {
                "status": "failed",
                "command": command,
                "error": str(e)
            }
    
    async def _generate_manual_instruction(self, step: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """生成手动执行指导"""
        description = step.get("description", "")
        
        instruction = {
            "title": f"手动执行: {description}",
            "steps": ["1. 根据步骤描述执行相应操作", "2. 观察执行结果", "3. 记录重要信息"],
            "expected_result": step.get("expected_result", ""),
            "time_estimate": 300
        }
        
        if "网络" in description:
            instruction["steps"] = [
                "1. 打开命令提示符或终端",
                "2. 执行网络诊断命令",
                "3. 检查输出结果",
                "4. 记录关键信息"
            ]
        elif "配置" in description:
            instruction["steps"] = [
                "1. 备份当前配置",
                "2. 打开配置文件或管理界面",
                "3. 修改相关配置项",
                "4. 保存并重启服务"
            ]
        
        return instruction
    
    async def _get_interface_spec(self, interface_name: str) -> Optional[Dict[str, Any]]:
        """获取接口规范"""
        # 先从缓存中获取
        if interface_name in self.interface_specs:
            return self.interface_specs[interface_name]
        
        # 尝试从知识库加载接口文档
        try:
            # 这里应该调用知识智能体来获取接口文档
            # 目前使用模拟数据
            mock_interface_spec = await self._create_mock_interface_spec(interface_name)
            if mock_interface_spec:
                self.interface_specs[interface_name] = mock_interface_spec
                return mock_interface_spec
        except Exception as e:
            logger.error("Failed to load interface spec", interface_name=interface_name, error=str(e))
        
        return None
    
    async def _create_mock_interface_spec(self, interface_name: str) -> Optional[Dict[str, Any]]:
        """创建模拟接口规范"""
        # 基于接口名称创建模拟规范
        mock_specs = {
            "网络连通性测试": {
                "name": "网络连通性测试",
                "path": "/connectivity/ping",
                "method": "POST",
                "parameters": {
                    "body": [
                        {"name": "target", "type": "string", "required": True, "description": "目标IP地址"},
                        {"name": "count", "type": "integer", "required": False, "default": 5, "description": "ping次数"},
                        {"name": "timeout", "type": "integer", "required": False, "default": 3, "description": "超时时间"}
                    ]
                }
            },
            "端口状态查询": {
                "name": "端口状态查询",
                "path": "/devices/{device_id}/ports",
                "method": "GET",
                "parameters": {
                    "path": [
                        {"name": "device_id", "type": "string", "required": True, "description": "设备ID"}
                    ],
                    "query": [
                        {"name": "status", "type": "string", "required": False, "description": "端口状态过滤"}
                    ]
                }
            },
            "端口配置": {
                "name": "端口配置",
                "path": "/devices/{device_id}/ports/{port_id}/config",
                "method": "PUT",
                "parameters": {
                    "path": [
                        {"name": "device_id", "type": "string", "required": True, "description": "设备ID"},
                        {"name": "port_id", "type": "string", "required": True, "description": "端口ID"}
                    ],
                    "body": [
                        {"name": "admin_status", "type": "string", "required": False, "description": "管理状态"}
                    ]
                }
            },
            "设备状态查询": {
                "name": "设备状态查询",
                "path": "/devices/{device_id}/status",
                "method": "GET",
                "parameters": {
                    "path": [
                        {"name": "device_id", "type": "string", "required": True, "description": "设备ID"}
                    ]
                }
            },
            "IP地址查询": {
                "name": "IP地址查询",
                "path": "/ip-management/ip-address/{ip_address}",
                "method": "GET",
                "parameters": {
                    "path": [
                        {"name": "ip_address", "type": "string", "required": True, "description": "IP地址"}
                    ]
                }
            }
        }
        
        return mock_specs.get(interface_name)
    
    async def _build_http_request(self, interface_spec: Dict[str, Any], parameters: Dict[str, Any]) -> HttpRequest:
        """构建 HTTP 请求"""
        method = interface_spec.get("method", "GET")
        path = interface_spec.get("path", "")
        
        # 处理路径参数
        path_params = interface_spec.get("parameters", {}).get("path", [])
        for param in path_params:
            param_name = param["name"]
            if param_name in parameters:
                path = path.replace(f"{{{param_name}}}", str(parameters[param_name]))
        
        # 处理查询参数
        query_params = {}
        query_param_specs = interface_spec.get("parameters", {}).get("query", [])
        for param in query_param_specs:
            param_name = param["name"]
            if param_name in parameters:
                query_params[param_name] = parameters[param_name]
        
        # 处理请求体参数
        json_data = None
        body_param_specs = interface_spec.get("parameters", {}).get("body", [])
        if body_param_specs:
            json_data = {}
            for param in body_param_specs:
                param_name = param["name"]
                if param_name in parameters:
                    json_data[param_name] = parameters[param_name]
        
        # 创建请求对象
        request = HttpRequest(
            method=method,
            url=path,
            params=query_params if query_params else None,
            json_data=json_data
        )
        
        return request
    

    
    # 任务处理器实现
    async def _call_interface_task(self, task: AgentTask) -> Dict[str, Any]:
        """调用接口任务"""
        input_data = task.input_data
        interface_name = input_data.get("interface_name", "")
        parameters = input_data.get("parameters", {})
        context = input_data.get("context", {})
        
        result = await self._call_http_interface(
            interface_name, 
            {"parameters": parameters}, 
            context
        )
        
        return result
    
    async def _execute_command_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行命令任务"""
        input_data = task.input_data
        command = input_data.get("command", "")
        context = input_data.get("context", {})
        
        result = await self._execute_command(command, context)
        
        return result


import time