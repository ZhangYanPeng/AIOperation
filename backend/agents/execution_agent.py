"""
执行智能体
负责HTTP接口调用和执行结果处理
"""
from typing import Dict, List, Any, Optional, Union
import json
import httpx
import asyncio
from urllib.parse import urljoin, urlparse
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.services.execution.execution_engine import get_execution_engine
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
        self.interface_configs = {}
        self.default_timeout = 30
        self.max_retries = 3
        
        # 注册消息处理器
        self.register_message_handler("execution_request", self._handle_execution_request)
        self.register_message_handler("interface_call", self._handle_interface_call)
        self.register_message_handler("batch_execution", self._handle_batch_execution)
        
        # 注册任务处理器
        self.register_task_processor("call_interface", self._call_interface_task)
        self.register_task_processor("execute_command", self._execute_command_task)
    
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
        """调用HTTP接口"""
        try:
            interface_spec = await self._get_interface_spec(interface_name)
            if not interface_spec:
                return {
                    "status": "failed",
                    "error": f"未找到接口配置: {interface_name}",
                    "interface_name": interface_name
                }
            
            parameters = await self._auto_generate_parameters(
                interface_spec, 
                action_info.get("parameters", {}),
                context
            )
            
            request_config = await self._build_request_config(interface_spec, parameters)
            
            async with httpx.AsyncClient(timeout=httpx.Timeout(self.default_timeout)) as client:
                response = await client.request(**request_config)
                result = await self._process_response(response, interface_spec, interface_name)
                return result
                
        except Exception as e:
            logger.error("Interface call failed", interface_name=interface_name, error=str(e))
            return {
                "status": "failed",
                "error": str(e),
                "interface_name": interface_name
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
        if interface_name in self.interface_configs:
            return self.interface_configs[interface_name]
        
        # 模拟接口规范
        mock_specs = {
            "网络连通性测试": {
                "name": "网络连通性测试",
                "path": "/api/v1/network/connectivity/test",
                "method": "POST",
                "parameters": {
                    "body": [
                        {"name": "testType", "type": "string", "required": True, "default": "ping"},
                        {"name": "targets", "type": "array", "required": True},
                        {"name": "timeout", "type": "integer", "required": False, "default": 5}
                    ]
                }
            }
        }
        
        spec = mock_specs.get(interface_name)
        if spec:
            self.interface_configs[interface_name] = spec
        
        return spec
    
    async def _auto_generate_parameters(
        self, 
        interface_spec: Dict[str, Any], 
        provided_params: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """自动生成参数"""
        parameters = provided_params.copy()
        
        for param_type in ["path", "query", "body"]:
            param_list = interface_spec.get("parameters", {}).get(param_type, [])
            
            for param in param_list:
                param_name = param["name"]
                param_type_str = param["type"]
                required = param["required"]
                
                if param_name not in parameters:
                    if required:
                        value = await self._extract_from_context(param_name, param_type_str, context)
                        if value is not None:
                            parameters[param_name] = value
                        elif "default" in param:
                            parameters[param_name] = param["default"]
                        else:
                            parameters[param_name] = self._generate_default_value(param_name, param_type_str)
                    elif "default" in param:
                        parameters[param_name] = param["default"]
        
        return parameters
    
    async def _extract_from_context(self, param_name: str, param_type: str, context: Dict[str, Any]) -> Any:
        """从上下文提取参数"""
        mappings = {
            "targets": lambda ctx: ctx.get("test_targets", ["192.168.1.1", "192.168.1.100"]),
            "testType": lambda ctx: "ping",
            "timeout": lambda ctx: 5
        }
        
        if param_name in mappings:
            return mappings[param_name](context)
        
        return context.get(param_name)
    
    def _generate_default_value(self, param_name: str, param_type: str) -> Any:
        """生成默认值"""
        if param_type == "string":
            return "default_value"
        elif param_type == "integer":
            return 30 if "timeout" in param_name.lower() else 1
        elif param_type == "boolean":
            return True
        elif param_type == "array":
            return ["192.168.1.1"] if "target" in param_name.lower() else []
        else:
            return None
    
    async def _build_request_config(self, interface_spec: Dict[str, Any], parameters: Dict[str, Any]) -> Dict[str, Any]:
        """构建请求配置"""
        method = interface_spec.get("method", "GET")
        path = interface_spec.get("path", "")
        
        config = {
            "method": method,
            "url": f"http://localhost:8080{path}",
            "headers": {
                "Content-Type": "application/json",
                "Authorization": "Bearer test_token"
            }
        }
        
        body_params = interface_spec.get("parameters", {}).get("body", [])
        if body_params and method.upper() in ["POST", "PUT", "PATCH"]:
            body_data = {}
            for param in body_params:
                param_name = param["name"]
                if param_name in parameters:
                    body_data[param_name] = parameters[param_name]
            if body_data:
                config["json"] = body_data
        
        return config
    
    async def _process_response(self, response: httpx.Response, interface_spec: Dict[str, Any], interface_name: str) -> Dict[str, Any]:
        """处理响应结果"""
        if response.status_code >= 400:
            return {
                "status": "failed",
                "http_status": response.status_code,
                "error": f"HTTP错误: {response.status_code}",
                "interface_name": interface_name
            }
        
        try:
            response_data = response.json()
        except:
            response_data = {"raw_content": response.text}
        
        if isinstance(response_data, dict):
            business_code = response_data.get("code", response.status_code)
            if business_code != 200:
                return {
                    "status": "failed",
                    "http_status": response.status_code,
                    "business_code": business_code,
                    "error": response_data.get("message", "业务错误"),
                    "interface_name": interface_name
                }
        
        extracted_data = await self._extract_key_data(response_data, interface_spec)
        
        return {
            "status": "success",
            "http_status": response.status_code,
            "response_data": response_data,
            "extracted_data": extracted_data,
            "interface_name": interface_name
        }
    
    async def _extract_key_data(self, response_data: Dict[str, Any], interface_spec: Dict[str, Any]) -> Dict[str, Any]:
        """提取关键数据"""
        extracted = {}
        interface_name = interface_spec.get("name", "")
        
        if "连通性测试" in interface_name:
            data = response_data.get("data", {})
            extracted["success_count"] = data.get("successCount", 0)
            extracted["failure_count"] = data.get("failureCount", 0)
            extracted["test_summary"] = [
                {
                    "target": result.get("target"),
                    "status": result.get("status"),
                    "packet_loss": result.get("packetLoss", 100)
                }
                for result in data.get("results", [])
            ]
        
        return extracted
    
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