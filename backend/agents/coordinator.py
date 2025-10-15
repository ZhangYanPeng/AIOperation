"""
多智能体协调器
负责协调各个智能体之间的协作
"""
from typing import Dict, List, Any, Optional, AsyncGenerator
import asyncio
import time
import json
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
        # 直接打印到控制台，确保能看到
        print("🚀 ===== 智能体协调器初始化开始 =====")
        
        self.agents: Dict[str, BaseAgent] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.session_contexts: Dict[str, Dict[str, Any]] = {}
        self._init_agents()
        
        print(f"✅ ===== 智能体协调器初始化完成，共 {len(self.agents)} 个智能体 =====")
        print()
    
    async def _call_agent_with_streaming_heartbeat(
        self,
        agent,
        message,
        heartbeat_interval: float = 2.0,
        heartbeat_message: str = "正在处理..."
    ) -> AsyncGenerator:
        """
        调用智能体并实时发送心跳
        这是一个生成器，会 yield 心跳事件和最终响应
        """
        task = asyncio.create_task(agent.process_message(message))
        heartbeat_count = 0
        
        while not task.done():
            try:
                # 等待一小段时间
                await asyncio.wait_for(asyncio.shield(task), timeout=heartbeat_interval)
                break
            except asyncio.TimeoutError:
                # 超时后实时发送心跳事件
                heartbeat_count += 1
                yield {
                    "type": "heartbeat",
                    "message": f"{heartbeat_message} ({heartbeat_count * heartbeat_interval:.0f}s)",
                    "elapsed": heartbeat_count * heartbeat_interval
                }
        
        # 返回任务结果
        response = await task
        yield {"_response": response}  # 特殊标记，表示这是最终响应
    
    def _init_agents(self):
        """初始化智能体"""
        logger.info("🚀 [协调器] 开始初始化智能体...")
        
        # 诊断智能体
        diagnosis_agent = DiagnosisAgent()
        self.agents[diagnosis_agent.agent_id] = diagnosis_agent
        logger.info(f"✅ [协调器] 初始化智能体: {diagnosis_agent.agent_id} - {diagnosis_agent.name}")
        
        # 知识智能体
        knowledge_agent = KnowledgeAgent()
        self.agents[knowledge_agent.agent_id] = knowledge_agent
        logger.info(f"✅ [协调器] 初始化智能体: {knowledge_agent.agent_id} - {knowledge_agent.name}")
        
        # 执行智能体
        execution_agent = ExecutionAgent()
        self.agents[execution_agent.agent_id] = execution_agent
        logger.info(f"✅ [协调器] 初始化智能体: {execution_agent.agent_id} - {execution_agent.name}")
        
        # 分析智能体
        analysis_agent = AnalysisAgent()
        self.agents[analysis_agent.agent_id] = analysis_agent
        logger.info(f"✅ [协调器] 初始化智能体: {analysis_agent.agent_id} - {analysis_agent.name}")
        
        # 建立智能体间的协作关系
        self._setup_agent_collaborations()
        
        logger.info(
            "✅ [协调器] 智能体初始化完成",
            agent_count=len(self.agents),
            agents=list(self.agents.keys())
        )
    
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
        print(f"\n📥 [工作流] 收到用户消息")
        print(f"   • 会话 ID: {session_id}")
        print(f"   • 消息类型: {message_type}")
        print(f"   • 消息内容: {user_message[:50]}..." if len(user_message) > 50 else f"   • 消息内容: {user_message}")
        print()
        
        logger.info(
            "📥 [工作流] 收到用户消息",
            session_id=session_id,
            message_type=message_type,
            message_preview=user_message[:50] if len(user_message) > 50 else user_message
        )
        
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
            logger.info(
                "🤖 [工作流] 调用智能体处理消息",
                caller="coordinator",
                target_agent=target_agent.agent_id,
                agent_name=target_agent.name,
                message_type=message_type,
                session_id=session_id
            )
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
        """流式处理用户消息 - 逐步引导式诊断"""
        print(f"\n🌊 [工作流] 开始流式处理用户消息")
        print(f"   • 会话 ID: {session_id}")
        print(f"   • 消息类型: {message_type}")
        print(f"   • 消息内容: {user_message[:50]}..." if len(user_message) > 50 else f"   • 消息内容: {user_message}")
        print()
        
        logger.info(
            "🌊 [工作流] 开始流式处理用户消息",
            session_id=session_id,
            message_type=message_type,
            message_preview=user_message[:50] if len(user_message) > 50 else user_message
        )
        
        # 检查是否是执行结果反馈
        if message_type == "execution_result":
            logger.info(
                "📊 [工作流] 检测到执行结果反馈,调用process_execution_feedback",
                session_id=session_id
            )
            
            # 从上下文中提取执行结果
            execution_result = context.get("execution_data") if context else None
            
            if not execution_result:
                # 如果上下文中没有,尝试从消息内容中解析
                logger.warning("⚠️ [工作流] 上下文中未找到execution_data,尝试从消息解析")
                # 构造一个简单的执行结果
                execution_result = {
                    "step": "unknown",
                    "status": "success",
                    "result": {},
                    "feedback_message": user_message
                }
            
            # 调用执行反馈处理方法
            async for event in self.process_execution_feedback(
                session_id=session_id,
                execution_result=execution_result
            ):
                yield event
            
            return  # 执行反馈处理完成,直接返回
        
        # 发送思考状态
        yield {
            "type": "thinking",
            "status": "analyzing",
            "message": "正在分析问题...",
            "progress": 10
        }
        
        # 更新会话上下文
        if session_id not in self.session_contexts:
            self.session_contexts[session_id] = {
                "original_problem": user_message,
                "previous_steps": [],
                "step_count": 0
            }
        
        if context:
            self.session_contexts[session_id].update(context)
        
        yield {
            "type": "thinking",
            "status": "classifying",
            "message": "正在分类问题类型...",
            "progress": 20
        }
        
        # 第一步：调用分析智能体进行问题分类
        analysis_agent = self.agents.get("analysis_agent")
        classification_result = None
        
        if analysis_agent:
            try:
                # 推送调用智能体的状态到前端
                yield {
                    "type": "agent_call",
                    "agent_id": "analysis_agent",
                    "agent_name": "数据分析专家",
                    "action": "问题分类",
                    "message": "正在调用分析智能体进行问题分类...",
                    "progress": 25
                }
                
                # 创建问题分类消息
                classification_message = AgentMessage(
                    id=f"classification_{session_id}",
                    sender="coordinator",
                    receiver="analysis_agent",
                    content=user_message,
                    message_type="problem_classification",
                    metadata={
                        "session_id": session_id,
                        "context": self.session_contexts[session_id]
                    },
                    timestamp=time.time()
                )
                
                # 调用分析智能体进行分类
                print(f"\n🤖 [工作流] 调用智能体: analysis_agent (数据分析专家) - 问题分类")
                print(f"   • 调用方: coordinator")
                print(f"   • 消息类型: problem_classification")
                print(f"   • 会话 ID: {session_id}")
                print()
                
                logger.info(
                    "🤖 [工作流] 调用智能体",
                    step="问题分类",
                    caller="coordinator",
                    target_agent="analysis_agent",
                    agent_name="数据分析专家",
                    message_type="problem_classification",
                    session_id=session_id
                )
                
                # 在调用智能体前，先yield一个思考状态
                yield {
                    "type": "thinking",
                    "status": "calling_llm",
                    "message": "正在等待AI进行问题分类...",
                    "progress": 28
                }
                
                # 调用分析智能体（带实时流式心跳）
                classification_response = None
                async for event in self._call_agent_with_streaming_heartbeat(
                    analysis_agent,
                    classification_message,
                    heartbeat_interval=2.0,
                    heartbeat_message="正在等待AI分类结果"
                ):
                    if "_response" in event:
                        # 这是最终响应
                        classification_response = event["_response"]
                    else:
                        # 这是心跳事件，实时yield
                        yield event
                
                # 调试：检查分类响应
                logger.info(
                    "🔍 [协调器] 分类智能体响应详情",
                    has_response=classification_response is not None,
                    has_metadata=classification_response.metadata is not None if classification_response else False,
                    metadata_keys=list(classification_response.metadata.keys()) if classification_response and classification_response.metadata else [],
                    session_id=session_id
                )
                
                # 智能体调用完成后，立即yield状态更新
                yield {
                    "type": "thinking",
                    "status": "classification_processing",
                    "message": "问题分类结果已返回，正在处理...",
                    "progress": 33
                }
                
                if classification_response and classification_response.metadata:
                    classification_result = classification_response.metadata.get("classification_result")
                    
                    # 调试：检查分类结果
                    logger.info(
                        "🔍 [协调器] 分类结果详情",
                        has_classification_result=classification_result is not None,
                        classification_result=classification_result,
                        session_id=session_id
                    )
                    
                    if classification_result:  # 添加空值检查
                        # 更新会话上下文，保存分类结果
                        self.session_contexts[session_id]["classification"] = classification_result
                        
                        logger.info(f"Problem classified as: {classification_result.get('diagnosis_type', 'unknown')}",
                                   confidence=classification_result.get("confidence", 0.0))
                        
                        # 推送分类结果状态
                        step_update_event = {
                            "type": "step_update",
                            "step": "问题分类完成",
                            "message": f"问题已分类为：{classification_result.get('diagnosis_type')}",
                            "progress": 35
                        }
                        logger.info(f"📤 [协调器] 准备发送 step_update 事件: {step_update_event}")
                        yield step_update_event
                        
                        classification_event = {
                            "type": "classification",
                            "diagnosis_type": classification_result.get("diagnosis_type"),
                            "parameters": classification_result.get("parameters", {}),
                            "confidence": classification_result.get("confidence", 0.0),
                            "reasoning": classification_result.get("reasoning", "")
                        }
                        logger.info(f"📤 [协调器] 准备发送 classification 事件: {classification_event}")
                        yield classification_event
                        logger.info("✅ [协调器] classification 事件已 yield")
                    else:
                        logger.warning(
                            "⚠️ [协调器] 分类结果为空",
                            session_id=session_id
                        )
                    
            except Exception as e:
                logger.error(f"Problem classification failed: {e}")
                # 分类失败时使用默认分类
                classification_result = {
                    "diagnosis_type": "general_diagnosis",
                    "parameters": {},
                    "confidence": 0.3,
                    "reasoning": f"分类失败，使用默认分类: {str(e)}"
                }
                self.session_contexts[session_id]["classification"] = classification_result
        
        if not classification_result:
            # 如果没有分析智能体或分类失败，使用默认分类
            classification_result = {
                "diagnosis_type": "general_diagnosis",
                "parameters": {},
                "confidence": 0.5,
                "reasoning": "无法进行自动分类，使用通用诊断"
            }
            self.session_contexts[session_id]["classification"] = classification_result
        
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
            # 使用新的逐步诊断方法
            problem_description = self.session_contexts[session_id].get("original_problem", user_message)
            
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
            
            # 先查询知识库获取相关诊断流程
            knowledge_agent = self.agents.get("knowledge_agent")
            
            # 基于分类结果获取知识库信息
            classification = self.session_contexts[session_id].get("classification", {})
            diagnosis_type = classification.get("diagnosis_type", "general_diagnosis")
            knowledge_doc = classification.get("knowledge_doc")  # 分类结果中明确指定的知识文档
            
            # 如果分类结果中已明确指定了知识文档，直接使用，无需再次搜索
            if knowledge_doc:
                logger.info(
                    "📚 [工作流] 分类结果已明确诊断流程文档",
                    knowledge_doc=knowledge_doc,
                    diagnosis_type=diagnosis_type,
                    session_id=session_id
                )
                
                yield {
                    "type": "step_update",
                    "step": "确定诊断流程",
                    "message": f"已确定诊断流程文档：{knowledge_doc}",
                    "progress": 40
                }
                
                yield {
                    "type": "thinking",
                    "status": "knowledge_identified",
                    "message": f"已确定诊断流程文档：{knowledge_doc}",
                    "progress": 75
                }
                
                # 基于已知知识文档执行诊断
                knowledge_results = [{"metadata": {"title": knowledge_doc, "file_name": knowledge_doc}}]
            else:
                # 分类结果未明确指定知识文档，需要搜索知识库
                logger.info(
                    "🔍 [工作流] 分类结果未指定知识文档，开始搜索知识库",
                    diagnosis_type=diagnosis_type,
                    session_id=session_id
                )
                
                yield {
                    "type": "thinking",
                    "status": "searching_knowledge",
                    "message": "正在查询知识库中的诊断流程...",
                    "progress": 70
                }
                
                # 查询知识库获取相关的诊断流程文档
                knowledge_results = []
                if knowledge_agent:
                    try:
                        # 根据分类结果构建更精确的知识库查询
                        # 优先使用分类结果中的知识库查询关键词
                        knowledge_query = classification.get("knowledge_base_query")
                        if not knowledge_query:
                            # 如果没有预定义的查询关键词，使用默认规则
                            if diagnosis_type == "website_access":
                                knowledge_query = f"网站访问故障 诊断流程 {problem_description}"
                            elif diagnosis_type == "network_connectivity":
                                knowledge_query = f"网络连通性 诊断流程 {problem_description}"
                            elif diagnosis_type == "service_health":
                                knowledge_query = f"服务健康检查 诊断流程 {problem_description}"
                            else:
                                knowledge_query = f"通用诊断 诊断流程 {problem_description}"
                        
                        # 推送调用知识智能体状态
                        yield {
                            "type": "agent_call",
                            "agent_id": "knowledge_agent",
                            "agent_name": "知识专家",
                            "action": "知识库查询",
                            "message": "正在查询知识库获取诊断流程...",
                            "progress": 45
                        }
                        
                        # 创建知识查询消息
                        knowledge_message = AgentMessage(
                            id=f"knowledge_query_{session_id}",
                            sender="coordinator",
                            receiver="knowledge_agent",
                            content=knowledge_query,
                            message_type="knowledge_query",
                            metadata={
                                "context": self.session_contexts[session_id],
                                "session_id": session_id
                            },
                            timestamp=time.time()
                        )
                        
                        # 查询知识库
                        print(f"\n🤖 [工作流] 调用智能体: knowledge_agent (知识专家) - 知识库查询")
                        print(f"   • 调用方: coordinator")
                        print(f"   • 消息类型: knowledge_query")
                        print(f"   • 查询内容: {knowledge_query[:100]}..." if len(knowledge_query) > 100 else f"   • 查询内容: {knowledge_query}")
                        print(f"   • 会话 ID: {session_id}")
                        print()
                        
                        logger.info(
                            "🤖 [工作流] 调用智能体",
                            step="知识库查询",
                            caller="coordinator",
                            target_agent="knowledge_agent",
                            agent_name="知识专家",
                            message_type="knowledge_query",
                            query=knowledge_query,
                            session_id=session_id
                        )
                        
                        # 调用知识智能体（带实时流式心跳）
                        knowledge_response = None
                        async for event in self._call_agent_with_streaming_heartbeat(
                            knowledge_agent,
                            knowledge_message,
                            heartbeat_interval=2.0,
                            heartbeat_message="正在查询知识库"
                        ):
                            if "_response" in event:
                                # 这是最终响应
                                knowledge_response = event["_response"]
                            else:
                                # 这是心跳事件，实时yield
                                yield event
                        if knowledge_response and knowledge_response.metadata:
                            knowledge_results = knowledge_response.metadata.get("search_results", [])
                            
                            logger.info(f"Found {len(knowledge_results)} knowledge documents for diagnosis")
                            
                            # 推送知识库查询结果
                            yield {
                                "type": "step_update",
                                "step": "知识库查询完成",
                                "message": f"已查找到 {len(knowledge_results)} 个相关知识文档",
                                "progress": 55
                            }
                            
                    except Exception as e:
                        logger.error(f"Knowledge query failed: {e}")
            
            # 基于分类结果执行相应的诊断流程
            classification = self.session_contexts[session_id].get("classification", {})
            diagnosis_type = classification.get("diagnosis_type", "general_diagnosis")
            knowledge_doc = classification.get("knowledge_doc")  # 从分类结果中获取明确指定的知识文档
            
            # 检查是否为网站访问故障诊断，且已找到相关知识库
            if diagnosis_type == "website_access":
                # 如果分类结果已明确指定知识文档，直接使用
                if knowledge_doc:
                    # 分类结果已明确指定文档，直接使用该文档
                    title = knowledge_doc
                    logger.info(
                        "📚 [工作流] 使用分类结果中明确指定的知识文档",
                        knowledge_doc=knowledge_doc,
                        diagnosis_type=diagnosis_type,
                        session_id=session_id
                    )
                else:
                    # 如果没有明确指定，则从搜索结果中查找
                    title = None
                    for result in knowledge_results:
                        metadata = result.get("metadata", {})
                        result_title = metadata.get("title", "")
                        if "website" in result_title.lower() or "网站" in result_title or "diagnosis_flow_website" in metadata.get("file_name", ""):
                            title = result_title
                            break
                
                # 如果找到了知识文档（不管是明确指定还是搜索找到的）
                if title:
                    # 推送读取知识文档状态
                    yield {
                        "type": "step_update",
                        "step": "读取知识文档",
                        "message": f"正在读取诊断流程文档：{title}",
                        "progress": 60
                    }
                    
                    # 读取知识库文档内容
                    knowledge_content = await self._read_knowledge_document(title)
                    
                    if not knowledge_content:
                        logger.warning(
                            "⚠️ [工作流] 无法读取知识文档内容",
                            knowledge_doc=title,
                            session_id=session_id
                        )
                        # 如果读取失败，降级到通用流程
                        title = None
                    else:
                        # 推送提取第一步的状态
                        yield {
                            "type": "step_update",
                            "step": "提取诊断步骤",
                            "message": "正在从知识文档中提取第一步诊断步骤...",
                            "progress": 65
                        }
                        
                        # 使用 LLM 从知识文档中提取第一步
                        first_step = await self._extract_first_step_from_knowledge(
                            knowledge_content=knowledge_content,
                            knowledge_doc=title,
                            classification=classification,
                            problem_description=problem_description
                        )
                        
                        if not first_step:
                            logger.error(
                                "❌ [工作流] LLM提取第一步失败（可能是模型未预热或超时）",
                                knowledge_doc=title,
                                session_id=session_id
                            )
                            # 返回错误，不使用硬编码降级
                            yield {
                                "type": "error",
                                "message": "LLM服务超时，请确保Ollama服务正常运行并已预热模型（执行: ollama run qwen2:7b）"
                            }
                            return
                        
                        # 🔑 关键修复：对提取出的步骤进行参数映射
                        step_data = first_step.get("step", {})
                        api_call = step_data.get("api_call")
                        
                        if api_call:
                            logger.info(
                                "🔄 [工作流] 开始应用参数映射",
                                original_api_call=api_call,
                                parameters=classification.get("parameters", {})
                            )
                            
                            # 应用知识库驱动的参数映射
                            mapped_api_call = await self._apply_parameter_mapping_from_knowledge(
                                api_call=api_call,
                                context=self.session_contexts[session_id],
                                parameters=classification.get("parameters", {}),
                                previous_results=[]
                            )
                            
                            # 更新 step_data 中的 api_call
                            step_data["api_call"] = mapped_api_call
                            first_step["step"] = step_data
                            
                            logger.info(
                                "✅ [工作流] 参数映射完成",
                                mapped_api_call=mapped_api_call
                            )
                        
                        logger.info(
                            "📦 [工作流] 即将发送 step_update 事件",
                            step="生成诊断建议"
                        )
                        
                        # 推送步骤提取成功的状态
                        yield {
                            "type": "step_update",
                            "step": "生成诊断建议",
                            "message": "已成功提取诊断步骤，正在生成建议...",
                            "progress": 70
                        }
                        
                        logger.info(
                            "📦 [工作流] 即将发送 thinking 事件",
                            status="knowledge_found"
                        )
                        
                        # 找到了网站诊断流程文档，基于此文档执行结构化诊断
                        yield {
                            "type": "thinking",
                            "status": "knowledge_found",
                            "message": f"已找到网站访问故障诊断流程文档：{title}",
                            "progress": 75
                        }
                        
                        logger.info(
                            "📦 [工作流] 准备发送 next_step 事件",
                            first_step_preview=str(first_step)[:200]
                        )
                        
                        # 发送基于知识库的第一步建议
                        # 修正：统一使用next_step字段名，并将command转换为api_call对象
                        step_data = first_step.get("step", {})
                        
                        logger.info(
                            "📝 [工作流] 提取 step_data",
                            step_data_preview=str(step_data)[:200]
                        )
                        
                        # 如果command是JSON字符串，解析为api_call对象
                        if "command" in step_data and isinstance(step_data["command"], str):
                            try:
                                import json
                                api_call = json.loads(step_data["command"])
                                step_data["api_call"] = api_call
                                logger.info("🔄 [工作流] 已将 command 转换为 api_call")
                            except:
                                pass  # 如果解析失败，保持原样
                        
                        logger.info(
                            "🚀 [工作流] 即将发送 next_step 事件",
                            analysis=first_step.get("analysis", "")[:100],
                            step_description=step_data.get("description", ""),
                            has_api_call=bool(step_data.get("api_call"))
                        )
                        
                        yield {
                            "type": "next_step",
                            "analysis": first_step.get("analysis", ""),
                            "next_step": step_data,  # 修正：使用next_step而不是step
                            "confidence": first_step.get("confidence", 0.95),
                            "status": "continue",
                            "knowledge_driven": True,
                            "session_context": {
                                "step_count": 1,
                                "original_problem": problem_description,
                                "classification": classification
                            }
                        }
                        
                        logger.info("✅ [工作流] next_step 事件已发送")
                        
                        yield {
                            "type": "complete",
                            "session_id": session_id,
                            "message": "基于知识库的网站访问故障诊断流程已启动"
                        }
                        
                        logger.info("🏁 [工作流] complete 事件已发送")
                        
                        # 更新会话上下文
                        self.session_contexts[session_id]["step_count"] = 1
                        self.session_contexts[session_id]["diagnosis_flow"] = "website_access"
                        self.session_contexts[session_id]["knowledge_doc"] = title
                        
                        return  # 基于知识库的流程已完成，直接返回
            
            # 如果没有找到相关的知识库文档，降级到通用诊断流程
            logger.warning(
                "⚠️ [工作流] 未找到对应的知识库文档，降级到通用诊断流程",
                diagnosis_type=diagnosis_type,
                knowledge_doc=classification.get("knowledge_doc"),
                session_id=session_id
            )
            
            yield {
                "type": "thinking",
                "status": "fallback_generic",
                "message": "未找到对应的知识库文档，使用通用诊断流程...",
                "progress": 80
            }
            
            # 使用知识库结果增强的诊断方法 - 使用通用LLM生成方式
            knowledge_context = {
                **self.session_contexts[session_id],
                "knowledge_base_results": knowledge_results
            }
            
            # 使用原有的LLM生成方式
            next_step_data = await diagnosis_agent.llm_service.generate_next_step(
                problem_description=problem_description,
                context=knowledge_context
            )
            
            # 更新会话上下文
            self.session_contexts[session_id]["step_count"] += 1
            
            yield {
                "type": "thinking",
                "status": "complete",
                "message": "分析完成",
                "progress": 90
            }
            
            # 发送下一步建议
            # 修正：统一使用next_step字段名
            yield {
                "type": "next_step",
                "analysis": next_step_data.get("analysis", ""),
                "next_step": next_step_data.get("next_step", {}),  # 修正：使用next_step而不是step
                "confidence": next_step_data.get("confidence", 0.8),
                "status": next_step_data.get("status", "continue"),
                "session_context": {
                    "step_count": self.session_contexts[session_id]["step_count"],
                    "original_problem": self.session_contexts[session_id]["original_problem"]
                }
            }
            
            yield {
                "type": "complete",
                "session_id": session_id,
                "message": "下一步建议生成完成"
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
    
    async def process_execution_feedback(
        self,
        session_id: str,
        execution_result: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """处理执行反馈并生成下一步 - 基于知识库驱动"""
        yield {
            "type": "thinking",
            "status": "processing_feedback",
            "message": "正在分析执行结果...",
            "progress": 20
        }
        
        # 更新会话上下文
        if session_id not in self.session_contexts:
            yield {
                "type": "error",
                "message": "会话上下文不存在"
            }
            return
            
        # 记录执行结果
        if "execution_results" not in self.session_contexts[session_id]:
            self.session_contexts[session_id]["execution_results"] = []
        
        self.session_contexts[session_id]["execution_results"].append(execution_result)
        self.session_contexts[session_id]["last_execution_result"] = execution_result
        
        logger.info(
            "📊 [协调器] 收到执行反馈",
            session_id=session_id,
            execution_result_preview=str(execution_result)[:200],
            current_step=self.session_contexts[session_id].get("step_count", 0)
        )
        
        # 获取诊断智能体
        diagnosis_agent = self.agents.get("diagnosis_agent")
        if not diagnosis_agent or not diagnosis_agent.llm_service:
            yield {
                "type": "error",
                "message": "诊断智能体不可用"
            }
            return
        
        try:
            yield {
                "type": "thinking",
                "status": "generating_next",
                "message": "基于执行结果生成下一步...",
                "progress": 40
            }
            
            # 检查是否是知识库驱动的诊断流程
            diagnosis_flow = self.session_contexts[session_id].get("diagnosis_flow")
            knowledge_doc = self.session_contexts[session_id].get("knowledge_doc")
            
            if diagnosis_flow and knowledge_doc:
                # 基于知识库生成下一步
                logger.info(
                    "📚 [协调器] 使用知识库驱动生成下一步",
                    diagnosis_flow=diagnosis_flow,
                    knowledge_doc=knowledge_doc,
                    session_id=session_id
                )
                
                yield {
                    "type": "thinking",
                    "status": "knowledge_driven",
                    "message": f"基于知识库《{knowledge_doc}》生成下一步建议...",
                    "progress": 60
                }
                
                # 获取知识库中的步骤
                # 从session_context中获取已解析的步骤
                knowledge_steps = self.session_contexts[session_id].get("knowledge_steps", [])
                
                if not knowledge_steps:
                    # 如果没有保存的步骤,使用默认的网站诊断流程
                    if diagnosis_flow == "website_access":
                        knowledge_steps = await self._parse_website_diagnosis_steps("")
                    else:
                        knowledge_steps = []
                
                # 生成下一步
                next_step_data = await self._generate_knowledge_driven_next_step(
                    problem_description=self.session_contexts[session_id].get("original_problem", ""),
                    knowledge_steps=knowledge_steps,
                    context=self.session_contexts[session_id],
                    diagnosis_agent=diagnosis_agent
                )
                
                # 更新步骤计数
                self.session_contexts[session_id]["step_count"] += 1
                
                yield {
                    "type": "thinking",
                    "status": "complete",
                    "message": "下一步生成完成",
                    "progress": 90
                }
                
            else:
                # 通用LLM生成方式
                logger.info(
                    "⚠️ [协调器] 使用通用LLM生成下一步（非知识库驱动）",
                    session_id=session_id
                )
                
                problem_description = self.session_contexts[session_id].get("original_problem", "")
                next_step_data = await diagnosis_agent.llm_service.generate_next_step(
                    problem_description=problem_description,
                    context=self.session_contexts[session_id]
                )
                
                # 更新步骤计数
                self.session_contexts[session_id]["step_count"] += 1
            
            # 修正：统一使用next_step字段名
            yield {
                "type": "next_step",
                "analysis": next_step_data.get("analysis", ""),
                "next_step": next_step_data.get("next_step", {}),
                "confidence": next_step_data.get("confidence", 0.8),
                "status": next_step_data.get("status", "continue"),
                "session_context": {
                    "step_count": self.session_contexts[session_id]["step_count"],
                    "original_problem": self.session_contexts[session_id]["original_problem"]
                }
            }
            
            yield {
                "type": "complete",
                "session_id": session_id,
                "message": "反馈处理完成"
            }
            
        except Exception as e:
            error_msg = str(e) or f"未知错误：{type(e).__name__}"
            logger.error("Process execution feedback failed", error=error_msg, session_id=session_id)
            import traceback
            logger.error("Stack trace", stack_trace=traceback.format_exc())
            yield {
                "type": "error",
                "message": f"处理执行反馈失败: {error_msg}"
            }
    
    def _route_message(self, message: AgentMessage) -> Optional[BaseAgent]:
        """路由消息到合适的智能体"""
        message_type = message.message_type
        
        # 根据消息类型路由
        target_agent = None
        if message_type in ["diagnosis_request", "problem_analysis"]:
            target_agent = self.agents.get("diagnosis_agent")
        elif message_type in ["execution_request", "command_execution"]:
            target_agent = self.agents.get("execution_agent")
        elif message_type in ["knowledge_query", "document_search"]:
            target_agent = self.agents.get("knowledge_agent")
        elif message_type in ["data_analysis", "log_analysis"]:
            target_agent = self.agents.get("analysis_agent")
        else:
            # 默认路由到诊断智能体
            target_agent = self.agents.get("diagnosis_agent")
        
        # 记录路由信息
        if target_agent:
            logger.info(
                "🔀 [工作流] 消息路由",
                message_type=message_type,
                target_agent=target_agent.agent_id,
                agent_name=target_agent.name,
                sender=message.sender
            )
        else:
            logger.warning(
                "⚠️ [工作流] 未找到合适的智能体",
                message_type=message_type
            )
        
        return target_agent
    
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
    
    async def _extract_diagnosis_steps_from_knowledge(
        self, 
        knowledge_results: List[Dict[str, Any]], 
        classification: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """从知识库结果中提取结构化的诊断步骤"""
        structured_steps = []
        
        diagnosis_type = classification.get("diagnosis_type", "")
        
        for result in knowledge_results:
            content = result.get("content", "")
            metadata = result.get("metadata", {})
            title = metadata.get("title", "")
            
            # 如果是网站访问故障的诊断文档
            if diagnosis_type == "website_access" and (
                "web_site_diagnosis" in title.lower() or 
                "网站故障" in content or 
                "网站访问" in content
            ):
                steps = await self._parse_website_diagnosis_steps(content)
                structured_steps.extend(steps)
            
            # 其他诊断类型的处理可以在这里扩展
        
        return structured_steps
    
    async def _parse_website_diagnosis_steps(self, content: str) -> List[Dict[str, Any]]:
        """解析网站诊断步骤"""
        steps = []
        
        # 如果没有内容,返回默认的标准网站诊断流程
        if not content:
            logger.info("📚 [协调器] 使用默认的网站诊断流程")
            return [
                {
                    "step_number": 1,
                    "name": "DNS解析检查",
                    "description": "验证域名解析是否正常工作",
                    "execution_type": "auto",
                    "api_call": {
                        "method": "POST",
                        "endpoint": "/api/v1/dns/resolve",
                        "payload": {
                            "domain": "${domain}"
                        }
                    },
                    "expected_result": "确认域名能正确解析到服务器IP地址",
                    "next_conditions": {
                        "success": "proceed_to_step_2",
                        "failure": "dns_troubleshooting"
                    }
                },
                {
                    "step_number": 2,
                    "name": "网络连通性测试",
                    "description": "测试到目标服务器的网络连通性",
                    "execution_type": "auto",
                    "api_call": {
                        "method": "POST",
                        "endpoint": "/api/v1/ping/test",
                        "payload": {
                            "target": "${resolved_ip}",
                            "count": 4
                        }
                    },
                    "expected_result": "确认网络路径是否畅通",
                    "next_conditions": {
                        "success": "proceed_to_step_3",
                        "failure": "network_issue"
                    }
                },
                {
                    "step_number": 3,
                    "name": "Web服务可用性检查",
                    "description": "检查Web服务器和应用程序的运行状态",
                    "execution_type": "auto",
                    "api_call": {
                        "method": "POST",
                        "endpoint": "/api/v1/http/check",
                        "payload": {
                            "url": "http://${domain}",
                            "timeout": 10
                        }
                    },
                    "expected_result": "确认Web服务是否正常提供服务",
                    "next_conditions": {
                        "success": "diagnosis_complete",
                        "failure": "web_service_issue"
                    }
                }
            ]
        
        # 解析文档中的排查步骤
        if "第一步：DNS解析检查" in content:
            steps.append({
                "step_number": 1,
                "name": "DNS解析检查",
                "description": "验证域名解析是否正常工作",
                "execution_type": "auto",
                "api_call": {
                    "method": "POST",
                    "endpoint": "/api/v1/dns/resolve",
                    "payload": {
                        "domain": "${domain}"
                    }
                },
                "expected_result": "确认域名能正确解析到服务器IP地址",
                "next_conditions": {
                    "success": "proceed_to_step_2",
                    "failure": "dns_troubleshooting"
                }
            })
        
        if "第二步：网络连通性测试" in content:
            steps.append({
                "step_number": 2,
                "name": "网络连通性测试",
                "description": "测试到目标服务器的网络连通性",
                "execution_type": "auto",
                "api_call": {
                    "method": "POST",
                    "endpoint": "/api/v1/ping/test",
                    "payload": {
                        "target": "${resolved_ip}",
                        "count": 4
                    }
                },
                "expected_result": "确认网络路径是否畅通",
                "next_conditions": {
                    "success": "proceed_to_step_4",
                    "failure": "proceed_to_step_3"
                }
            })
        
        if "第三步：网络路径分析" in content:
            steps.append({
                "step_number": 3,
                "name": "网络路径分析",
                "description": "分析到目标服务器的网络传输路径",
                "execution_type": "auto",
                "api_call": {
                    "service": "network_management",
                    "action": "traceroute",
                    "parameters": {
                        "target": "${resolved_ip}",
                        "max_hops": 30
                    }
                },
                "expected_result": "定位网络传输的中断点或瓶颈",
                "next_conditions": {
                    "success": "proceed_to_step_4",
                    "failure": "network_path_issue"
                }
            })
        
        if "第四步：Web服务可用性检查" in content:
            steps.append({
                "step_number": 4,
                "name": "Web服务可用性检查",
                "description": "检查Web服务器和应用程序的运行状态",
                "execution_type": "auto",
                "api_call": {
                    "service": "network_management",
                    "action": "http_check",
                    "parameters": {
                        "url": "http://${domain}",
                        "timeout": 10,
                        "follow_redirects": True
                    }
                },
                "expected_result": "确认Web服务是否正常提供服务",
                "next_conditions": {
                    "success": "diagnosis_complete",
                    "failure": "web_service_issue"
                }
            })
        
        return steps
    
    async def _generate_knowledge_driven_next_step(
        self,
        problem_description: str,
        knowledge_steps: List[Dict[str, Any]],
        context: Dict[str, Any],
        diagnosis_agent: Any
    ) -> Dict[str, Any]:
        """基于知识库步骤生成下一步建议"""
        
        # 获取当前执行步骤
        current_step_count = context.get("step_count", 0)
        classification = context.get("classification", {})
        parameters = classification.get("parameters", {})
        
        # 找到下一个要执行的步骤
        next_step_info = None
        for step in knowledge_steps:
            if step.get("step_number", 0) == current_step_count + 1:
                next_step_info = step
                break
        
        if not next_step_info:
            # 没有更多步骤，诊断完成
            return {
                "analysis": "🎉 诊断流程已完成。基于知识库中的标准诊断流程，所有建议的步骤已经执行完毕。",
                "next_step": {
                    "description": "诊断流程完成",
                    "command": "",
                    "execution_type": "manual",
                    "tips": "请根据前面的执行结果进行分析并采取相应的解决措施。"
                },
                "confidence": 0.9,
                "status": "resolved"
            }
        
        # 基于知识库的参数映射
        api_call = next_step_info.get("api_call", {})
        if api_call:
            # 使用知识库驱动的参数替换
            api_call = await self._apply_parameter_mapping_from_knowledge(
                api_call=api_call,
                context=context,
                parameters=parameters,
                previous_results=context.get("execution_results", [])
            )
        
        # 生成基于知识库的下一步建议
        return {
            "analysis": f"📚 根据知识库中的标准诊断流程，接下来需要执行第{next_step_info.get('step_number')}步：{next_step_info.get('name')}。\n\n操作说明：{next_step_info.get('description')}",
            "next_step": {
                "description": next_step_info.get("description", ""),
                "command": json.dumps(api_call) if api_call else "",
                "execution_type": next_step_info.get("execution_type", "manual"),
                "tips": f"这是根据知识库《{next_step_info.get('source_doc', '网站诊断指南')}》中的标准流程执行的第{next_step_info.get('step_number')}步操作。预期结果：{next_step_info.get('expected_result', '')}",
                "step_info": next_step_info  # 保存完整的步骤信息供前端使用
            },
            "confidence": 0.95,  # 基于知识库的建议具有更高的置信度
            "status": "continue",
            "knowledge_driven": True  # 标记这是知识库驱动的建议
        }
    
    async def shutdown(self):
        """关闭协调器"""
        logger.info("Shutting down agent coordinator")
        
        # 清理智能体
        for agent in self.agents.values():
            agent.clear_history()
        
        # 清理会话上下文
        self.session_contexts.clear()
        
        logger.info("Agent coordinator shutdown complete")
    
    async def _read_knowledge_document(self, document_name: str) -> Optional[str]:
        """读取知识库文档内容"""
        from agents.knowledge_reader import get_knowledge_reader
        
        reader = get_knowledge_reader()
        return await reader.read_document(document_name)
    
    async def _apply_parameter_mapping_from_knowledge(
        self,
        api_call: Dict[str, Any],
        context: Dict[str, Any],
        parameters: Dict[str, Any],
        previous_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        基于知识库的参数映射和替换
        
        这个方法从 knowledge_base/mappings/parameter_mapping_network.md 中获取参数映射规则，
        然后使用 KnowledgeAgent 来应用这些规则。
        
        Args:
            api_call: API调用信息，包含 payload 等字段
            context: 当前上下文
            parameters: 从问题描述中提取的参数
            previous_results: 之前的执行结果
            
        Returns:
            替换后的 api_call
        """
        try:
            logger.info(
                "📚 [参数映射] 开始基于知识库的参数映射",
                api_call=api_call,
                parameters=parameters,
                has_previous_results=len(previous_results) > 0
            )
            
            # 1. 读取参数映射知识库文档
            mapping_knowledge = await self._read_knowledge_document("parameter_mapping_network.md")
            
            if not mapping_knowledge:
                logger.warning("⚠️ [参数映射] 未找到参数映射知识库，使用默认替换逻辑")
                return self._fallback_parameter_replacement(api_call, parameters, previous_results)
            
            logger.info("📖 [参数映射] 成功读取参数映射知识库", doc_length=len(mapping_knowledge))
            
            # 2. 使用 KnowledgeAgent 和 LLM 来应用映射规则
            diagnosis_agent = self.agents.get("diagnosis_agent")
            if not diagnosis_agent or not diagnosis_agent.llm_service or not diagnosis_agent.llm_service.provider:
                logger.warning("⚠️ [参数映射] 无法获取LLM服务，使用默认替换逻辑")
                return self._fallback_parameter_replacement(api_call, parameters, previous_results)
            
            # 3. 构造 LLM 提示词，让它根据知识库规则替换参数
            system_prompt = f"""你是一个参数映射专家。请根据以下知识库中的参数映射规则，将 API 调用中的占位符替换为实际值。

# 参数映射知识库
{mapping_knowledge}

# 映射原则：
1. **优先级**：用户提供的参数 > 上一步执行结果 > 上下文信息
2. **格式转换**：根据目标 API 要求进行格式转换（如 IP 转 URL）
3. **智能提取**：从复杂的 JSON 响应中提取关键字段（如从result.primary_ip提取IP地址）
4. **上下文保持**：确保诊断过程中的关键信息不丢失

# 输出要求：
- 只输出一个完整的JSON对象，不要有任何其他内容
- 保持 api_call 的原有结构（包含method, endpoint, payload字段）
- 将所有占位符（如 ${{domain}}, ${{target}}, ${{resolved_ip}} 等）替换为实际值
- 如果无法确定某个参数的值，保留占位符
- 确保输出的JSON格式正确，可以被json.loads()解析
"""
            
            user_prompt = f"""请处理以下 API 调用的参数映射：

# 当前 API 调用：
```json
{json.dumps(api_call, ensure_ascii=False, indent=2)}
```

# 可用的参数来源：

## 1. 用户提供的参数：
```json
{json.dumps(parameters, ensure_ascii=False, indent=2)}
```

## 2. 上一步执行结果：
```json
{json.dumps(previous_results[-1] if previous_results else {}, ensure_ascii=False, indent=2)}
```

## 3. 上下文信息：
```json
{json.dumps({k: v for k, v in context.items() if k in ["target_info", "dns_result", "ping_result", "http_result", "execution_results"]}, ensure_ascii=False, indent=2)}
```

请根据知识库中的映射规则，将占位符替换为实际值，并返回完整的 api_call JSON 对象。
只输出JSON，不要有任何其他文字说明。
"""
            
            # 调用 LLM 进行参数映射
            logger.info(
                "🤖 [参数映射] 开始调用 LLM",
                prompt_length=len(user_prompt),
                system_length=len(system_prompt)
            )
            
            try:
                response = await diagnosis_agent.llm_service.provider.generate(
                    prompt=user_prompt,
                    system=system_prompt,
                    temperature=0.1,  # 使用低温度确保结果稳定
                    max_tokens=2000
                )
                logger.info("✅ [参数映射] LLM 调用成功", response_length=len(response))
            except Exception as llm_error:
                logger.error(f"❌ [参数映射] LLM 调用失败: {llm_error}", exc_info=True)
                logger.warning("⚠️ [参数映射] LLM 调用失败，使用默认替换逻辑")
                return self._fallback_parameter_replacement(api_call, parameters, previous_results)
            
            # 解析 LLM 响应
            response_text = response.strip()
            
            # 提取 JSON
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            try:
                mapped_api_call = json.loads(response_text)
                logger.info(
                    "📚 [知识库驱动] 参数映射成功",
                    original_payload=api_call.get("payload"),
                    mapped_payload=mapped_api_call.get("payload")
                )
                return mapped_api_call
            except json.JSONDecodeError as e:
                logger.error(f"❌ [参数映射] LLM返回的JSON解析失败: {e}")
                logger.error(f"原始响应: {response_text[:500]}")
                logger.warning("⚠️ [参数映射] 使用默认替换逻辑")
                return self._fallback_parameter_replacement(api_call, parameters, previous_results)
                
        except Exception as e:
            logger.error(f"知识库驱动的参数映射失败: {e}", exc_info=True)
            return self._fallback_parameter_replacement(api_call, parameters, previous_results)
    
    def _fallback_parameter_replacement(
        self,
        api_call: Dict[str, Any],
        parameters: Dict[str, Any],
        previous_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        默认的参数替换逻辑（当知识库不可用时作为后备）
        注意：这是临时后备方案，不应该被广泛使用
        """
        logger.warning("使用后备的参数替换逻辑（非知识库驱动）")
        
        api_payload = api_call.get("payload", {})
        
        # 1. 从用户参数中替换
        for param_name, param_value in parameters.items():
            placeholder = f"${{{param_name}}}"
            for key, value in list(api_payload.items()):
                if isinstance(value, str) and placeholder in value:
                    api_payload[key] = value.replace(placeholder, str(param_value))
                    logger.info(f"✅ [参数替换] {placeholder} -> {param_value}")
        
        # 2. 从上一步结果中提取常见参数
        if previous_results:
            last_result = previous_results[-1]
            
            # 尝试不同的结果结构
            result_data = None
            
            # 情兵1: result 字段
            if "result" in last_result:
                result_data = last_result.get("result", {})
            # 情兵2: data 字段 (前端 callRealAPI 的包装格式)
            elif "data" in last_result:
                result_data = last_result.get("data", {})
            # 情兵3: 直接就是结果
            else:
                result_data = last_result
            
            logger.info(
                "🔍 [参数替换] 从上一步结果提取参数",
                result_data_keys=list(result_data.keys()) if isinstance(result_data, dict) else "not_dict",
                has_primary_ip="primary_ip" in result_data if isinstance(result_data, dict) else False
            )
            
            # DNS -> Ping: primary_ip -> target
            if "${resolved_ip}" in str(api_payload) or "${target}" in str(api_payload):
                # 尝试多种可能的字段名
                ip_value = None
                if isinstance(result_data, dict):
                    ip_value = result_data.get("primary_ip") or result_data.get("resolved_ip") or result_data.get("ip")
                
                if ip_value:
                    logger.info(f"✅ [参数替换] 从DNS结果提取IP: {ip_value}")
                    for key, value in list(api_payload.items()):
                        if isinstance(value, str):
                            if "${resolved_ip}" in value:
                                api_payload[key] = value.replace("${resolved_ip}", str(ip_value))
                                logger.info(f"✅ [参数替换] ${{resolved_ip}} -> {ip_value}")
                            if "${target}" in value:
                                api_payload[key] = value.replace("${target}", str(ip_value))
                                logger.info(f"✅ [参数替换] ${{target}} -> {ip_value}")
                else:
                    logger.warning("⚠️ [参数替换] 未能从上一步结果中提取IP地址")
            
            # Ping -> HTTP: target -> url
            if "${url}" in str(api_payload):
                if "target" in result_data and "domain" in parameters:
                    url = f"http://{parameters['domain']}"
                    for key, value in list(api_payload.items()):
                        if isinstance(value, str) and "${url}" in value:
                            api_payload[key] = value.replace("${url}", url)
                            logger.info(f"✅ [参数替换] ${{url}} -> {url}")
        
        logger.info(
            "📊 [参数替换] 后备替换完成",
            final_payload=api_payload
        )
        
        return api_call
    
    async def _extract_first_step_from_knowledge(
        self,
        knowledge_content: str,
        knowledge_doc: str,
        classification: Dict[str, Any],
        problem_description: str
    ) -> Optional[Dict[str, Any]]:
        """从知识文档中提取第一步诊断建议"""
        from agents.knowledge_reader import get_knowledge_reader
        
        # 获取诊断智能体的LLM提供者
        diagnosis_agent = self.agents.get("diagnosis_agent")
        if not diagnosis_agent or not diagnosis_agent.llm_service or not diagnosis_agent.llm_service.provider:
            logger.error("无法获取LLM提供者")
            return None
        
        reader = get_knowledge_reader()
        return await reader.extract_first_step_with_llm(
            knowledge_content=knowledge_content,
            knowledge_doc=knowledge_doc,
            classification=classification,
            llm_provider=diagnosis_agent.llm_service.provider
        )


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