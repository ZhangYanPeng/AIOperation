"""
诊断智能体
主要负责问题分析和诊断逻辑，协调其他智能体协作
"""
from typing import Dict, List, Any, Optional, AsyncGenerator
import asyncio
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.core.logging import get_logger

logger = get_logger(__name__)


class DiagnosisAgent(BaseAgent):
    """诊断智能体 - 增强版本，支持多智能体协作"""
    
    def __init__(self):
        super().__init__(
            agent_id="diagnosis_agent",
            role=AgentRole.DIAGNOSIS,
            name="诊断专家",
            description="专业的运维问题诊断专家，擅长分析各种系统问题并协调多智能体协作"
        )
        
        # 注册消息处理器
        self.register_message_handler("diagnosis_request", self._handle_diagnosis_request)
        self.register_message_handler("feedback", self._handle_feedback)
        self.register_message_handler("collaboration_response", self._handle_collaboration_response)
        self.register_message_handler("execution_complete", self._handle_execution_complete)
        
        # 注册任务处理器
        self.register_task_processor("diagnose_problem", self._diagnose_problem_task)
        self.register_task_processor("coordinate_agents", self._coordinate_agents_task)
        self.register_task_processor("generate_report", self._generate_report_task)
        
        # 协作状态管理
        self.active_collaborations = {}
        self.diagnosis_sessions = {}
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        await self.receive_message(message)
        
        if message.message_type == "diagnosis_request":
            # 处理诊断请求
            return await self._handle_diagnosis_request(message)
        elif message.message_type == "feedback":
            # 处理反馈信息
            return await self._handle_feedback(message)
        else:
            # 默认响应
            response_content = "收到消息，正在处理中..."
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="response"
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_name = task.name
        
        if task_name == "diagnose_problem":
            return await self._diagnose_problem_task(task)
        elif task_name == "coordinate_agents":
            return await self._coordinate_agents_task(task)
        elif task_name == "generate_report":
            return await self._generate_report_task(task)
        elif task_name == "analyze_symptoms":
            return await self._analyze_symptoms(task.input_data)
        elif task_name == "generate_solution":
            return await self._generate_solution(task.input_data)
        else:
            raise ValueError(f"Unknown task: {task_name}")
    
    async def _handle_diagnosis_request(self, message: AgentMessage) -> AgentMessage:
        """处理诊断请求 - 增强版本，支持多智能体协作"""
        content = message.content
        metadata = message.metadata
        session_id = metadata.get("session_id", "default")
        
        logger.info(
            "👨‍⚕️ [诊断智能体] 处理诊断请求",
            session_id=session_id,
            message_id=message.id
        )
        
        # 提取问题描述和上下文
        problem_description = metadata.get("problem_description", content)
        context = metadata.get("context", {})
        
        # 创建诊断会话
        self.diagnosis_sessions[session_id] = {
            "problem_description": problem_description,
            "context": context,
            "stage": "analysis",
            "knowledge_results": None,
            "analysis_results": None,
            "execution_plan": None,
            "execution_results": []
        }
        
        try:
            # 多阶段协作诊断
            diagnosis_result = await self._collaborative_diagnosis(session_id, problem_description, context)
            
            response_content = diagnosis_result.get("summary", "诊断完成")
            response_metadata = {
                "diagnosis_result": diagnosis_result,
                "session_id": session_id,
                "collaboration_complete": True
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="diagnosis_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Collaborative diagnosis failed", session_id=session_id, error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"诊断过程出现错误: {str(e)}",
                message_type="diagnosis_response",
                metadata={"error": str(e), "session_id": session_id}
            )
    
    async def _handle_feedback(self, message: AgentMessage) -> AgentMessage:
        """处理反馈信息"""
        feedback_data = message.metadata.get("feedback", {})
        execution_result = feedback_data.get("execution_result")
        
        if execution_result:
            # 分析执行结果
            analysis = await self.llm_service.analyze_execution_result(
                command=execution_result.get("command", ""),
                output=execution_result.get("output", ""),
                error=execution_result.get("error")
            )
            
            response_content = f"执行结果分析：\n{analysis}"
            response_metadata = {
                "analysis": analysis,
                "feedback_processed": True
            }
        else:
            response_content = "已收到反馈信息，继续诊断中..."
            response_metadata = {"feedback_processed": True}
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="feedback_response",
            metadata=response_metadata
        )
    
    async def _handle_collaboration_response(self, message: AgentMessage) -> AgentMessage:
        """处理协作响应"""
        collaboration_data = message.metadata.get("collaboration_result", {})
        agent_id = message.sender
        
        response_content = f"收到来自{agent_id}的协作响应"
        response_metadata = {
            "collaboration_processed": True,
            "agent_id": agent_id,
            "result": collaboration_data
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="collaboration_ack",
            metadata=response_metadata
        )
    
    async def _handle_execution_complete(self, message: AgentMessage) -> AgentMessage:
        """处理执行完成消息"""
        execution_data = message.metadata.get("execution_result", {})
        
        response_content = "执行完成，正在分析结果..."
        response_metadata = {
            "execution_processed": True,
            "result": execution_data
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="execution_ack",
            metadata=response_metadata
        )
    
    # 任务处理器实现
    
    async def _diagnose_problem_task(self, task: AgentTask) -> Dict[str, Any]:
        """诊断问题任务"""
        input_data = task.input_data
        problem_description = input_data.get("problem_description", "")
        context = input_data.get("context", {})
        session_id = input_data.get("session_id", "task_session")
        
        # 使用协作诊断
        result = await self._collaborative_diagnosis(session_id, problem_description, context)
        
        return result
    
    async def _coordinate_agents_task(self, task: AgentTask) -> Dict[str, Any]:
        """协调智能体任务"""
        input_data = task.input_data
        agent_tasks = input_data.get("agent_tasks", [])
        
        coordination_results = []
        
        # 并发执行多个智能体任务
        tasks = []
        for agent_task in agent_tasks:
            agent_id = agent_task.get("agent_id")
            task_description = agent_task.get("task_description")
            task_data = agent_task.get("input_data", {})
            
            if agent_id in self.collaborators:
                task_coro = self.request_collaboration(
                    target_agent_id=agent_id,
                    task_description=task_description,
                    input_data=task_data
                )
                tasks.append(task_coro)
        
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    coordination_results.append({
                        "agent_task_index": i,
                        "status": "failed",
                        "error": str(result)
                    })
                else:
                    coordination_results.append({
                        "agent_task_index": i,
                        "status": "success",
                        "result": result
                    })
        
        return {
            "coordination_results": coordination_results,
            "total_tasks": len(agent_tasks),
            "successful_tasks": sum(1 for r in coordination_results if r["status"] == "success")
        }
    
    async def _generate_report_task(self, task: AgentTask) -> Dict[str, Any]:
        """生成报告任务"""
        input_data = task.input_data
        session_id = input_data.get("session_id")
        
        if session_id in self.diagnosis_sessions:
            session = self.diagnosis_sessions[session_id]
            report = await self._generate_final_diagnosis_report(session)
            return report
        else:
            return {"error": f"Session {session_id} not found"}
    
    # 保留原有的辅助方法并增强
        """分析症状"""
        symptoms = input_data.get("symptoms", [])
        system_info = input_data.get("system_info", {})
        
        symptoms_text = "\n".join([f"- {symptom}" for symptom in symptoms])
        system_text = "\n".join([f"{k}: {v}" for k, v in system_info.items()])
        
        analysis_prompt = f"""
        系统信息：
        {system_text}
        
        观察到的症状：
        {symptoms_text}
        
        请分析这些症状可能指向的问题类型和严重程度。
        """
        
        analysis = await self.llm_service.provider.generate(
            prompt=analysis_prompt,
            system="你是一个专业的运维诊断专家，擅长从症状分析问题。",
            temperature=0.3
        )
        
        return {
            "symptom_analysis": analysis,
            "severity_level": self._assess_severity(symptoms),
            "problem_category": self._categorize_problem(symptoms)
        }
    
    async def _generate_solution(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """生成解决方案"""
        problem_analysis = input_data.get("problem_analysis", "")
        execution_results = input_data.get("execution_results", [])
        
        # 综合分析所有信息
        solution_prompt = f"""
        问题分析：
        {problem_analysis}
        
        执行结果：
        {self._format_execution_results(execution_results)}
        
        请提供具体的解决方案和实施步骤。
        """
        
        solution = await self.llm_service.provider.generate(
            prompt=solution_prompt,
            system="你是一个专业的运维专家，需要提供具体可行的解决方案。",
            temperature=0.5
        )
        
        return {
            "solution": solution,
            "implementation_steps": await self._extract_implementation_steps(solution),
            "risk_assessment": await self._assess_solution_risk(solution),
            "rollback_plan": await self._generate_rollback_plan(solution)
        }
    
    async def _extract_possible_causes(self, diagnosis: str) -> List[str]:
        """从诊断结果中提取可能原因"""
        # 简单实现，实际可以使用更复杂的NLP技术
        causes = []
        lines = diagnosis.split('\n')
        
        for line in lines:
            if any(keyword in line for keyword in ['原因', '可能', '导致', '由于']):
                causes.append(line.strip())
        
        return causes[:5]  # 返回前5个可能原因
    
    def _assess_severity(self, symptoms: List[str]) -> str:
        """评估严重程度"""
        high_severity_keywords = ['宕机', '无法访问', '数据丢失', '严重错误']
        medium_severity_keywords = ['缓慢', '偶尔', '轻微', '警告']
        
        for symptom in symptoms:
            if any(keyword in symptom for keyword in high_severity_keywords):
                return "高"
            elif any(keyword in symptom for keyword in medium_severity_keywords):
                return "中"
        
        return "低"
    
    def _categorize_problem(self, symptoms: List[str]) -> str:
        """问题分类"""
        categories = {
            "性能": ["缓慢", "延迟", "负载", "CPU", "内存"],
            "网络": ["连接", "超时", "网络", "ping", "DNS"],
            "存储": ["磁盘", "空间", "IO", "读写", "存储"],
            "服务": ["服务", "进程", "端口", "启动", "停止"]
        }
        
        for category, keywords in categories.items():
            for symptom in symptoms:
                if any(keyword in symptom for keyword in keywords):
                    return category
        
        return "其他"
    
    def _format_execution_results(self, results: List[Dict]) -> str:
        """格式化执行结果"""
        formatted = []
        for result in results:
            command = result.get("command", "")
            output = result.get("output", "")
            formatted.append(f"命令: {command}\n输出: {output}\n")
        
        return "\n".join(formatted)
    
    async def _extract_implementation_steps(self, solution: str) -> List[str]:
        """提取实施步骤"""
        # 简单实现，提取包含数字或步骤关键词的行
        steps = []
        lines = solution.split('\n')
        
        for line in lines:
            if any(keyword in line for keyword in ['步骤', '1.', '2.', '3.', '首先', '然后', '最后']):
                steps.append(line.strip())
        
        return steps
    
    async def _assess_solution_risk(self, solution: str) -> str:
        """评估解决方案风险"""
        high_risk_keywords = ['重启', '删除', '格式化', '停止服务']
        medium_risk_keywords = ['修改配置', '更新', '升级']
        
        if any(keyword in solution for keyword in high_risk_keywords):
            return "高风险"
        elif any(keyword in solution for keyword in medium_risk_keywords):
            return "中等风险"
        else:
            return "低风险"
    
    async def _generate_rollback_plan(self, solution: str) -> str:
        """生成回退方案"""
        rollback_prompt = f"""
        基于以下解决方案，请生成相应的回退方案：
        {solution}
        
        回退方案应该能够在解决方案出现问题时，快速恢复到原始状态。
        """
        
        rollback = await self.llm_service.provider.generate(
            prompt=rollback_prompt,
            system="你需要为运维操作提供安全的回退方案。",
            temperature=0.3
        )
        
        return rollback
    
    async def _retrieve_diagnosis_knowledge(self, problem_description: str) -> List[Dict[str, Any]]:
        """检索诊断相关知识库"""
        logger.info(
            "📚 [诊断智能体] 调用知识智能体检索诊断知识",
            caller="diagnosis_agent",
            target="knowledge_agent",
            query=problem_description[:100]
        )
        
        try:
            # 调用知识智能体检索相关知识
            if "knowledge_agent" in self.collaborators:
                knowledge_response = await self.request_collaboration(
                    target_agent_id="knowledge_agent",
                    task_description="检索诊断流程和接口文档",
                    input_data={
                        "query": problem_description,
                        "top_k": 5
                    }
                )
                
                knowledge_results = knowledge_response.get("search_results", [])
                logger.info(
                    "📚 [诊断智能体] 知识库检索完成",
                    results_count=len(knowledge_results)
                )
                return knowledge_results
            else:
                logger.warning("知识智能体不可用")
                return []
        except Exception as e:
            logger.error("检索知识库失败", error=str(e))
            return []
    
    async def _auto_execute_step_if_needed(
        self, 
        next_step_data: Dict[str, Any],
        problem_description: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """检查步骤是否需要自动执行接口调用"""
        next_step = next_step_data.get("next_step", {})
        step_description = next_step.get("description", "")
        
        logger.info(
            "🔍 [诊断智能体] 检查是否需要自动执行接口",
            step_description=step_description
        )
        
        # 定义需要自动调用接口的步骤模式
        auto_execution_patterns = {
            "域名解析": {
                "interface_name": "DNS解析",
                "interface_path": "/dns/resolve",
                "knowledge_doc": "api_parsing_dns.md",
                "param_extractor": self._extract_domain_from_description
            },
            "ping": {
                "interface_name": "网络连通性测试",
                "interface_path": "/connectivity/ping",
                "knowledge_doc": "api_parsing_ping.md",
                "param_extractor": self._extract_ip_from_context
            },
            "HTTP": {
                "interface_name": "HTTP服务检查",
                "interface_path": "/connectivity/http-check",
                "knowledge_doc": "api_parsing_http.md",
                "param_extractor": self._extract_url_from_context
            }
        }
        
        # 检查步骤描述是否匹配自动执行模式
        for pattern, config in auto_execution_patterns.items():
            if pattern in step_description:
                logger.info(
                    "✅ [诊断智能体] 识别到需要自动执行的步骤",
                    pattern=pattern,
                    interface_name=config["interface_name"],
                    step_desc=step_description
                )
                
                # 执行自动接口调用
                return await self._execute_interface_automatically(
                    pattern=pattern,
                    config=config,
                    problem_description=problem_description,
                    context=context
                )
        
        logger.info("ℹ️ [诊断智能体] 该步骤无需自动执行接口")
        return None
    
    async def _execute_interface_automatically(
        self,
        pattern: str,
        config: Dict[str, Any],
        problem_description: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """自动执行接口调用"""
        interface_name = config["interface_name"]
        knowledge_doc = config["knowledge_doc"]
        param_extractor = config["param_extractor"]
        
        logger.info(
            "🚀 [诊断智能体] 开始自动执行接口调用",
            caller="diagnosis_agent",
            target="execution_agent",
            interface=interface_name,
            knowledge_doc=knowledge_doc
        )
        
        try:
            # 1. 从知识库检索接口规范
            logger.info(
                "📚 [诊断智能体] 步骤1: 调用知识智能体检索接口规范",
                caller="diagnosis_agent",
                target="knowledge_agent",
                interface_name=interface_name
            )
            
            interface_spec = None
            if "knowledge_agent" in self.collaborators:
                interface_response = await self.request_collaboration(
                    target_agent_id="knowledge_agent",
                    task_description=f"查找接口文档: {interface_name}",
                    input_data={"interface_name": interface_name}
                )
                interface_spec = interface_response.get("interface_spec")
                
                if interface_spec:
                    logger.info(
                        "✅ [诊断智能体] 成功检索到接口规范",
                        interface=interface_name,
                        has_params=bool(interface_spec.get("parameters"))
                    )
                else:
                    logger.warning(
                        "⚠️ [诊断智能体] 未找到接口规范",
                        interface=interface_name
                    )
            
            # 2. 提取参数
            logger.info("🔧 [诊断智能体] 步骤2: 提取接口调用参数")
            parameters = param_extractor(problem_description, context)
            logger.info(
                "✅ [诊断智能体] 参数提取完成",
                parameters=parameters
            )
            
            # 3. 调用执行智能体
            logger.info(
                "🎯 [诊断智能体] 步骤3: 调用执行智能体执行接口",
                caller="diagnosis_agent",
                target="execution_agent",
                interface=interface_name,
                parameters=parameters
            )
            
            if "execution_agent" in self.collaborators:
                execution_result = await self.request_collaboration(
                    target_agent_id="execution_agent",
                    task_description=f"调用接口: {interface_name}",
                    input_data={
                        "interface_name": interface_name,
                        "parameters": parameters,
                        "context": context
                    }
                )
                
                logger.info(
                    "✅ [诊断智能体] 接口调用完成",
                    interface=interface_name,
                    status=execution_result.get("status"),
                    http_status=execution_result.get("http_status")
                )
                
                # 4. 返回执行结果
                return {
                    "type": "auto_executed",
                    "analysis": f"已自动执行{interface_name}接口",
                    "step": {
                        "description": f"自动调用{interface_name}",
                        "interface_name": interface_name,
                        "parameters": parameters,
                        "execution_type": "auto"
                    },
                    "execution_result": execution_result,
                    "confidence": 0.9,
                    "status": "continue",
                    "summary": f"已自动执行{interface_name}，状态: {execution_result.get('status')}"
                }
            else:
                logger.error("执行智能体不可用")
                return None
                
        except Exception as e:
            logger.error(
                "自动执行接口失败",
                interface=interface_name,
                error=str(e)
            )
            return None
    
    def _extract_domain_from_description(self, problem_description: str, context: Dict[str, Any]) -> Dict[str, str]:
        """从问题描述中提取域名"""
        # 简单的域名提取逻辑，可以优化
        import re
        
        # 尝试从问题描述中提取域名
        domain_pattern = r'(?:www\.)?([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}'
        matches = re.findall(domain_pattern, problem_description)
        
        if matches:
            domain = matches[0] if isinstance(matches[0], str) else ''.join(matches[0])
            logger.info(f"从问题描述中提取到域名: {domain}")
            return {"domain": domain}
        
        # 如果没有找到，使用默认值
        logger.warning("未能从问题描述中提取域名，使用示例域名")
        return {"domain": "www.example.com"}
    
    def _extract_ip_from_context(self, problem_description: str, context: Dict[str, Any]) -> Dict[str, str]:
        """从上下文中提取IP地址"""
        # 从上一步的DNS解析结果中获取IP
        previous_results = context.get("previous_results", {})
        primary_ip = previous_results.get("primary_ip")
        
        if primary_ip:
            logger.info(f"从上下文中提取到IP: {primary_ip}")
            return {"target": primary_ip}
        
        # 尝试从问题描述中提取
        import re
        ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
        matches = re.findall(ip_pattern, problem_description)
        
        if matches:
            logger.info(f"从问题描述中提取到IP: {matches[0]}")
            return {"target": matches[0]}
        
        logger.warning("未能提取IP地址")
        return {"target": "8.8.8.8"}  # 默认值
    
    def _extract_url_from_context(self, problem_description: str, context: Dict[str, Any]) -> Dict[str, str]:
        """从上下文中提取URL"""
        # 从上一步的结果中获取IP或域名
        previous_results = context.get("previous_results", {})
        target = previous_results.get("target") or previous_results.get("primary_ip")
        
        if target:
            url = f"http://{target}"
            logger.info(f"构造URL: {url}")
            return {"url": url}
        
        # 尝试从问题描述中提取URL
        import re
        url_pattern = r'https?://[^\s]+'
        matches = re.findall(url_pattern, problem_description)
        
        if matches:
            logger.info(f"从问题描述中提取到URL: {matches[0]}")
            return {"url": matches[0]}
        
        logger.warning("未能提取URL")
        return {"url": "http://www.example.com"}

    async def _collaborative_diagnosis(
        self, 
        session_id: str, 
        problem_description: str, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """协作诊断 - 逐步引导式诊断的核心方法"""
        try:
            # 检查是否是首次诊断
            is_initial = context.get('previous_steps') is None or len(context.get('previous_steps', [])) == 0
            
            logger.info(
                "🔍 [诊断智能体] 开始协作诊断",
                session_id=session_id,
                is_initial=is_initial,
                problem=problem_description[:100]
            )
            
            if is_initial:
                # 首次诊断 - 先检索知识库获取诊断流程
                knowledge_results = await self._retrieve_diagnosis_knowledge(problem_description)
                
                # 将知识库结果加入上下文
                enriched_context = {"knowledge_base_results": knowledge_results}
                
                # 使用LLM服务生成下一步建议
                next_step_data = await self.llm_service.generate_next_step(
                    problem_description=problem_description,
                    context=enriched_context
                )
                
                # 检查是否需要自动调用接口
                auto_execution_result = await self._auto_execute_step_if_needed(
                    next_step_data, problem_description, context
                )
                
                if auto_execution_result:
                    # 如果已自动执行，返回执行结果
                    return auto_execution_result
                
                return {
                    "type": "next_step",
                    "analysis": next_step_data.get("analysis", ""),
                    "step": next_step_data.get("next_step", {}),
                    "confidence": next_step_data.get("confidence", 0.8),
                    "status": next_step_data.get("status", "continue"),
                    "summary": f"逐步诊断开始：{next_step_data.get('analysis', '')[:50]}..."
                }
            else:
                # 后续诊断，基于上一步的执行结果
                # 检索相关知识库
                knowledge_results = await self._retrieve_diagnosis_knowledge(problem_description)
                context["knowledge_base_results"] = knowledge_results
                
                next_step_data = await self.llm_service.generate_next_step(
                    problem_description=problem_description,
                    context=context
                )
                
                # 检查是否需要自动调用接口
                auto_execution_result = await self._auto_execute_step_if_needed(
                    next_step_data, problem_description, context
                )
                
                if auto_execution_result:
                    return auto_execution_result
                
                return {
                    "type": "next_step",
                    "analysis": next_step_data.get("analysis", ""), 
                    "step": next_step_data.get("next_step", {}),
                    "confidence": next_step_data.get("confidence", 0.8),
                    "status": next_step_data.get("status", "continue"),
                    "summary": f"基于执行结果的下一步：{next_step_data.get('analysis', '')[:50]}..."
                }
                
        except Exception as e:
            logger.error("Collaborative diagnosis failed", error=str(e))
            # 返回错误信息
            return {
                "type": "error",
                "analysis": f"诊断过程出现错误: {str(e)}",
                "step": {},
                "confidence": 0.0,
                "status": "error",
                "summary": f"诊断失败: {str(e)}"
            }