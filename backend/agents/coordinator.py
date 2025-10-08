"""
多智能体协调器
负责协调各个智能体之间的协作
"""
from typing import Dict, List, Any, Optional, AsyncGenerator
import asyncio
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask
from agents.diagnosis_agent import DiagnosisAgent
from agents.knowledge_agent import KnowledgeAgent
from agents.execution_agent import ExecutionAgent
from agents.analysis_agent import AnalysisAgent
from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentCoordinator:
    """智能体协调器"""
    
    def __init__(self):
        self.agents: Dict[str, BaseAgent] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.session_contexts: Dict[str, Dict[str, Any]] = {}
        self._init_agents()
    
    def _init_agents(self):
        """初始化智能体"""
        # 诊断智能体
        diagnosis_agent = DiagnosisAgent()
        self.agents[diagnosis_agent.agent_id] = diagnosis_agent
        
        # 知识智能体
        knowledge_agent = KnowledgeAgent()
        self.agents[knowledge_agent.agent_id] = knowledge_agent
        
        # 执行智能体
        execution_agent = ExecutionAgent()
        self.agents[execution_agent.agent_id] = execution_agent
        
        # 分析智能体
        analysis_agent = AnalysisAgent()
        self.agents[analysis_agent.agent_id] = analysis_agent
        
        # 建立智能体间的协作关系
        self._setup_agent_collaborations()
        
        logger.info("Agent coordinator initialized", agent_count=len(self.agents))
    
    def _setup_agent_collaborations(self):
        """建立智能体间的协作关系"""
        # 获取所有智能体
        diagnosis_agent = self.agents.get("diagnosis_agent")
        knowledge_agent = self.agents.get("knowledge_agent")
        execution_agent = self.agents.get("execution_agent")
        analysis_agent = self.agents.get("analysis_agent")
        
        if diagnosis_agent:
            # 诊断智能体与其他智能体建立协作关系
            if knowledge_agent:
                diagnosis_agent.add_collaborator(knowledge_agent)
            if execution_agent:
                diagnosis_agent.add_collaborator(execution_agent)
            if analysis_agent:
                diagnosis_agent.add_collaborator(analysis_agent)
        
        # 启动智能体消息处理循环
        asyncio.create_task(self._start_agent_message_processors())
    
    async def _start_agent_message_processors(self):
        """启动所有智能体的消息处理循环"""
        for agent in self.agents.values():
            try:
                await agent.start_message_processor()
                logger.info(f"Started message processor for agent {agent.agent_id}")
            except Exception as e:
                logger.error(f"Failed to start message processor for agent {agent.agent_id}", error=str(e))
    
    async def process_user_message(
        self,
        session_id: str,
        user_message: str,
        message_type: str = "diagnosis_request",
        context: Optional[Dict[str, Any]] = None
    ) -> AgentMessage:
        """处理用户消息"""
        # 更新会话上下文
        if session_id not in self.session_contexts:
            self.session_contexts[session_id] = {}
        
        if context:
            self.session_contexts[session_id].update(context)
        
        # 创建智能体消息
        agent_message = AgentMessage(
            id=f"user_msg_{session_id}",
            sender="user",
            receiver="diagnosis_agent",  # 默认发送给诊断智能体
            content=user_message,
            message_type=message_type,
            metadata={
                "session_id": session_id,
                "context": self.session_contexts[session_id],
                **(context or {})
            },
            timestamp=time.time()
        )
        
        # 路由消息到相应智能体
        target_agent = self._route_message(agent_message)
        if target_agent:
            response = await target_agent.process_message(agent_message)
            return response
        else:
            raise ValueError(f"No suitable agent found for message type: {message_type}")
    
    async def stream_process_user_message(
        self,
        session_id: str,
        user_message: str,
        message_type: str = "diagnosis_request",
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式处理用户消息"""
        # 发送思考状态
        yield {
            "type": "thinking",
            "status": "analyzing",
            "message": "正在分析问题...",
            "progress": 10
        }
        
        # 更新会话上下文
        if session_id not in self.session_contexts:
            self.session_contexts[session_id] = {}
        
        if context:
            self.session_contexts[session_id].update(context)
        
        yield {
            "type": "thinking",
            "status": "processing",
            "message": "调用智能体处理...",
            "progress": 30
        }
        
        # 获取诊断智能体
        diagnosis_agent = self.agents.get("diagnosis_agent")
        if not diagnosis_agent:
            yield {
                "type": "error",
                "message": "诊断智能体不可用"
            }
            return
        
        try:
            # 流式生成诊断结果
            problem_description = user_message
            logger.info("Starting stream diagnosis", problem=problem_description)
            
            # 确保LLM服务可用
            if not diagnosis_agent.llm_service:
                logger.error("LLM service not available")
                yield {
                    "type": "error",
                    "message": "LLM服务不可用：诊断智能体的LLM服务未初始化"
                }
                return
            
            # 确保LLM提供者可用
            if not diagnosis_agent.llm_service.provider:
                logger.error("LLM provider not available")
                yield {
                    "type": "error",
                    "message": "LLM提供者不可用：Ollama客户端未初始化"
                }
                return
            
            token_count = 0
            async for chunk in diagnosis_agent.llm_service.stream_diagnose_problem(
                problem_description=problem_description,
                context=self.session_contexts[session_id]
            ):
                token_count += 1
                
                # 立即记录每个token
                if chunk.strip():  # 只处理非空内容
                    # 多重方式强制输出日志
                    print(f"🔥 COORDINATOR PRINT: Yielding token {token_count}: '{chunk[:20]}...'")
                    import sys
                    sys.stdout.flush()
                    sys.stderr.flush()
                    
                    logger.info(f"Yielding token {token_count}: '{chunk[:20]}...'")
                    # 强制刷新日志输出
                    sys.stdout.flush()
                    yield {
                        "type": "token",
                        "token": chunk,
                        "is_complete": False
                    }
                    # 强制交出控制权，确保立即发送
                    await asyncio.sleep(0)
                    
            logger.info("Stream diagnosis completed", total_tokens=token_count)
            
            yield {
                "type": "thinking",
                "status": "generating_steps",
                "message": "生成执行步骤...",
                "progress": 80
            }
            
            # 生成执行步骤
            full_diagnosis = await diagnosis_agent.llm_service.diagnose_problem(
                problem_description=problem_description,
                context=self.session_contexts[session_id]
            )
            
            execution_steps = await diagnosis_agent.llm_service.generate_execution_steps(
                problem_analysis=full_diagnosis
            )
            
            yield {
                "type": "action_plan",
                "diagnosis": full_diagnosis,
                "execution_steps": execution_steps,
                "confidence": 0.8
            }
            
            yield {
                "type": "complete",
                "session_id": session_id,
                "message": "诊断完成"
            }
            
        except Exception as e:
            error_msg = str(e) or f"未知错误：{type(e).__name__}"
            logger.error("Stream processing failed", error=error_msg, exception_type=type(e).__name__)
            # 记录详细的堆栈跟踪
            import traceback
            logger.error("Stream processing stack trace", stack_trace=traceback.format_exc())
            yield {
                "type": "error",
                "message": f"处理失败: {error_msg}"
            }
    
    def _route_message(self, message: AgentMessage) -> Optional[BaseAgent]:
        """路由消息到合适的智能体"""
        message_type = message.message_type
        
        # 根据消息类型路由
        if message_type in ["diagnosis_request", "problem_analysis"]:
            return self.agents.get("diagnosis_agent")
        elif message_type in ["execution_request", "command_execution"]:
            return self.agents.get("execution_agent")
        elif message_type in ["knowledge_query", "document_search"]:
            return self.agents.get("knowledge_agent")
        elif message_type in ["data_analysis", "log_analysis"]:
            return self.agents.get("analysis_agent")
        else:
            # 默认路由到诊断智能体
            return self.agents.get("diagnosis_agent")
    
    async def handle_feedback(
        self,
        session_id: str,
        feedback_data: Dict[str, Any]
    ) -> AgentMessage:
        """处理执行反馈"""
        feedback_message = AgentMessage(
            id=f"feedback_{session_id}",
            sender="user",
            receiver="diagnosis_agent",
            content="执行反馈",
            message_type="feedback",
            metadata={
                "session_id": session_id,
                "feedback": feedback_data,
                "context": self.session_contexts.get(session_id, {})
            },
            timestamp=time.time()
        )
        
        diagnosis_agent = self.agents.get("diagnosis_agent")
        if diagnosis_agent:
            return await diagnosis_agent.process_message(feedback_message)
        else:
            raise ValueError("Diagnosis agent not available")
    
    async def execute_agent_task(
        self,
        agent_id: str,
        task_name: str,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行智能体任务"""
        agent = self.agents.get(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        task = agent.create_task(
            name=task_name,
            description=f"Execute {task_name} task",
            input_data=input_data
        )
        
        return await agent.run_task(task.id)
    
    def get_agent_status(self) -> Dict[str, Dict[str, Any]]:
        """获取所有智能体状态"""
        status = {}
        for agent_id, agent in self.agents.items():
            status[agent_id] = {
                "role": agent.role,
                "name": agent.name,
                "description": agent.description,
                "message_count": len(agent.message_history),
                "task_count": len(agent.tasks),
                "active_tasks": [
                    task.id for task in agent.tasks.values() 
                    if task.status in ["pending", "running"]
                ]
            }
        return status
    
    def get_session_context(self, session_id: str) -> Dict[str, Any]:
        """获取会话上下文"""
        return self.session_contexts.get(session_id, {})
    
    def update_session_context(
        self, 
        session_id: str, 
        updates: Dict[str, Any]
    ) -> None:
        """更新会话上下文"""
        if session_id not in self.session_contexts:
            self.session_contexts[session_id] = {}
        
        self.session_contexts[session_id].update(updates)
    
    def clear_session_context(self, session_id: str) -> None:
        """清除会话上下文"""
        if session_id in self.session_contexts:
            del self.session_contexts[session_id]
    
    async def shutdown(self):
        """关闭协调器"""
        logger.info("Shutting down agent coordinator")
        
        # 清理智能体
        for agent in self.agents.values():
            agent.clear_history()
        
        # 清理会话上下文
        self.session_contexts.clear()
        
        logger.info("Agent coordinator shutdown complete")


# 全局协调器实例
_coordinator: Optional[AgentCoordinator] = None


def get_agent_coordinator() -> AgentCoordinator:
    """获取智能体协调器实例"""
    global _coordinator
    if _coordinator is None:
        _coordinator = AgentCoordinator()
    return _coordinator


import time
import asyncio