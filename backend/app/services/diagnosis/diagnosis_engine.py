"""
智能诊断引擎 - 完全知识库驱动的故障诊断系统

核心特性:
1. 零硬编码业务逻辑 - 所有决策来自知识库
2. 动态决策树 - 基于执行结果自动调整诊断路径
3. 智能上下文管理 - 自动提取、压缩和传递关键信息
4. Ollama驱动 - 利用大模型理解自然语言规则
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import httpx

from .decision_tree import DynamicDecisionTree
from .context_manager import KnowledgeBasedContextManager
from ..llm.knowledge_driven_parser import KnowledgeDrivenParser

logger = logging.getLogger(__name__)


class KnowledgeDrivenDiagnosisEngine:
    """
    知识驱动的诊断引擎
    
    整合所有核心组件,提供端到端的智能诊断服务:
    - DynamicDecisionTree: 动态决策下一步
    - KnowledgeBasedContextManager: 智能上下文管理
    - KnowledgeDrivenParser: 智能结果解析
    """
    
    def __init__(
        self,
        knowledge_base_client,
        ollama_client,
        network_api_base_url: str = "http://localhost:9000"
    ):
        """
        初始化诊断引擎
        
        Args:
            knowledge_base_client: 知识库检索客户端
            ollama_client: Ollama AI客户端
            network_api_base_url: 网管API基础URL
        """
        self.kb_client = knowledge_base_client
        self.ollama_client = ollama_client
        self.network_api_base_url = network_api_base_url
        
        # 初始化核心组件
        self.context_manager = KnowledgeBasedContextManager(
            knowledge_base_client=knowledge_base_client,
            ollama_client=ollama_client
        )
        
        self.parser = KnowledgeDrivenParser(
            knowledge_base_client=knowledge_base_client,
            ollama_client=ollama_client
        )
        
        self.decision_tree = DynamicDecisionTree(
            knowledge_base_client=knowledge_base_client,
            ollama_client=ollama_client,
            context_manager=self.context_manager
        )
        
        # HTTP客户端
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def diagnose(
        self,
        diagnosis_type: str,
        user_input: Dict[str, Any],
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        执行智能诊断
        
        完全基于知识库驱动的诊断流程:
        1. 从知识库获取初始步骤
        2. 循环执行: 调用API -> 解析结果 -> 决策下一步
        3. 自动管理上下文和参数传递
        4. 返回完整的诊断报告
        
        Args:
            diagnosis_type: 诊断类型(如"website_access")
            user_input: 用户输入(如{"domain": "www.example.com"})
            session_id: 会话ID(可选)
            
        Returns:
            {
                "diagnosis_id": "uuid",
                "diagnosis_type": "website_access",
                "status": "completed",
                "conclusion": "诊断结论",
                "steps": [...],
                "diagnosis_path": [...],
                "context": {...}
            }
        """
        diagnosis_id = session_id or self._generate_diagnosis_id()
        
        logger.info(f"开始诊断: id={diagnosis_id}, type={diagnosis_type}, input={user_input}")
        
        try:
            # 初始化诊断上下文
            context = {
                "diagnosis_id": diagnosis_id,
                "diagnosis_type": diagnosis_type,
                "user_input": user_input,
                "diagnosis_path": [],
                "start_time": datetime.now().isoformat(),
                "extracted_info": {}
            }
            
            # 1. 获取初始步骤
            initial_step = await self.decision_tree.get_initial_step(
                diagnosis_type=diagnosis_type,
                user_input=user_input
            )
            
            if not initial_step:
                return self._build_error_result(
                    diagnosis_id=diagnosis_id,
                    error="无法获取初始诊断步骤"
                )
            
            # 2. 执行诊断循环
            steps_results = []
            current_step_info = initial_step
            max_steps = 20  # 防止无限循环
            
            for step_index in range(max_steps):
                logger.info(f"执行步骤 {step_index + 1}: {current_step_info.get('step_name')}")
                
                # 2.1 调用API
                api_result = await self._call_network_api(
                    endpoint=current_step_info.get("api_endpoint"),
                    parameters=current_step_info.get("parameters", {})
                )
                
                # 2.2 解析API结果
                parsed_result = await self.parser.parse_api_result(
                    api_name=current_step_info.get("step_name"),
                    result=api_result,
                    context=context
                )
                
                # 2.3 提取关键信息到上下文
                extracted_info = await self.context_manager.extract_key_info(
                    step_result=parsed_result,
                    step_name=current_step_info.get("step_name")
                )
                context["extracted_info"].update(extracted_info)
                
                # 2.4 记录步骤结果
                step_record = {
                    "step_index": step_index + 1,
                    "step_name": current_step_info.get("step_name"),
                    "api_endpoint": current_step_info.get("api_endpoint"),
                    "parameters": current_step_info.get("parameters"),
                    "api_result": api_result,
                    "parsed_result": parsed_result,
                    "timestamp": datetime.now().isoformat()
                }
                steps_results.append(step_record)
                
                # 2.5 决策下一步
                decision = await self.decision_tree.decide_next_step(
                    current_step=current_step_info.get("step_name"),
                    step_result=parsed_result,
                    context=context,
                    diagnosis_type=diagnosis_type
                )
                
                # 2.6 更新诊断路径
                context["diagnosis_path"] = decision.get("diagnosis_path", [])
                
                # 2.7 检查是否结束
                if decision.get("is_final") or decision.get("next_step") == "诊断结束":
                    logger.info(f"诊断结束: {decision.get('reason')}")
                    context["conclusion"] = decision.get("reason", "诊断完成")
                    break
                
                # 2.8 准备下一步
                next_step_name = decision.get("next_step")
                next_parameters = decision.get("parameters", {})
                
                # 从知识库获取下一步的API端点
                next_endpoint = await self._get_step_api_endpoint(
                    diagnosis_type=diagnosis_type,
                    step_name=next_step_name
                )
                
                current_step_info = {
                    "step_name": next_step_name,
                    "api_endpoint": next_endpoint,
                    "parameters": next_parameters
                }
                
                # 2.9 压缩上下文(防止过大)
                if step_index % 3 == 2:  # 每3步压缩一次
                    context["extracted_info"] = await self.context_manager.compress_context(
                        context=context["extracted_info"]
                    )
            
            # 3. 生成最终诊断报告
            context["end_time"] = datetime.now().isoformat()
            
            # 如果未生成结论,使用Ollama生成
            if "conclusion" not in context:
                context["conclusion"] = await self._generate_conclusion(
                    steps_results=steps_results,
                    context=context
                )
            
            diagnosis_result = {
                "diagnosis_id": diagnosis_id,
                "diagnosis_type": diagnosis_type,
                "status": "completed",
                "conclusion": context.get("conclusion"),
                "steps": steps_results,
                "diagnosis_path": context.get("diagnosis_path", []),
                "context": context,
                "total_steps": len(steps_results)
            }
            
            logger.info(f"诊断完成: id={diagnosis_id}, steps={len(steps_results)}")
            return diagnosis_result
            
        except Exception as e:
            logger.error(f"诊断执行失败: {e}", exc_info=True)
            return self._build_error_result(
                diagnosis_id=diagnosis_id,
                error=str(e)
            )
    
    async def _call_network_api(
        self,
        endpoint: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        调用网管API
        
        Args:
            endpoint: API端点(如"/dns/resolve")
            parameters: API参数
            
        Returns:
            API响应结果
        """
        try:
            url = f"{self.network_api_base_url}{endpoint}"
            logger.debug(f"调用网管API: {url}, params={parameters}")
            
            response = await self.http_client.post(
                url=url,
                json=parameters
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.debug(f"API响应: {result}")
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"API调用失败: {e.response.status_code}, {e.response.text}")
            return {
                "status": "error",
                "error": f"HTTP {e.response.status_code}",
                "message": e.response.text
            }
        except Exception as e:
            logger.error(f"API调用异常: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _get_step_api_endpoint(
        self,
        diagnosis_type: str,
        step_name: str
    ) -> str:
        """
        从知识库获取步骤对应的API端点
        
        Args:
            diagnosis_type: 诊断类型
            step_name: 步骤名称
            
        Returns:
            API端点路径
        """
        try:
            # 从知识库检索
            query = f"诊断流程 {diagnosis_type} {step_name} API端点"
            
            results = await self.kb_client.search(
                query=query,
                collection_name="diagnosis_flows",
                top_k=2
            )
            
            if not results:
                logger.warning(f"未找到API端点: {step_name}")
                return "/unknown"
            
            # 使用Ollama提取API端点
            knowledge = results[0].get("content", "")
            
            prompt = f"""
从以下知识库内容中提取"{step_name}"对应的API端点路径。

知识库内容:
{knowledge}

请直接输出API端点路径,如: /dns/resolve
不要包含任何其他文字。
"""
            
            response = await self.ollama_client.generate(
                model="qwen2:7b",
                prompt=prompt,
                temperature=0.1
            )
            
            endpoint = response.get("response", "").strip()
            
            # 清理可能的额外文字
            if "\n" in endpoint:
                endpoint = endpoint.split("\n")[0].strip()
            
            logger.debug(f"提取的API端点: {step_name} -> {endpoint}")
            return endpoint
            
        except Exception as e:
            logger.error(f"获取API端点失败: {e}", exc_info=True)
            return "/unknown"
    
    async def _generate_conclusion(
        self,
        steps_results: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """
        使用Ollama生成诊断结论
        
        基于所有步骤的执行结果,生成用户友好的诊断结论
        """
        try:
            # 简化步骤结果(只保留关键信息)
            simplified_steps = []
            for step in steps_results:
                simplified_steps.append({
                    "step_name": step.get("step_name"),
                    "parsed_result": step.get("parsed_result", {}).get("summary", "")
                })
            
            prompt = f"""
你是一个智能诊断专家。请基于以下诊断步骤结果,生成一个清晰、用户友好的诊断结论。

# 诊断类型
{context.get("diagnosis_type")}

# 用户输入
{context.get("user_input")}

# 诊断步骤结果
{simplified_steps}

# 任务
请生成一个200字以内的诊断结论,包括:
1. 问题是什么
2. 根本原因
3. 建议的解决方案

请使用用户友好的语言,避免过于技术化的术语。
"""
            
            response = await self.ollama_client.generate(
                model="qwen2:7b",
                prompt=prompt,
                temperature=0.3
            )
            
            conclusion = response.get("response", "").strip()
            return conclusion
            
        except Exception as e:
            logger.error(f"生成诊断结论失败: {e}", exc_info=True)
            return "诊断完成,但无法生成结论摘要。"
    
    def _build_error_result(
        self,
        diagnosis_id: str,
        error: str
    ) -> Dict[str, Any]:
        """
        构造错误结果
        """
        return {
            "diagnosis_id": diagnosis_id,
            "status": "error",
            "error": error,
            "steps": [],
            "diagnosis_path": [],
            "timestamp": datetime.now().isoformat()
        }
    
    def _generate_diagnosis_id(self) -> str:
        """
        生成诊断ID
        """
        import uuid
        return str(uuid.uuid4())
    
    async def close(self):
        """
        关闭资源
        """
        await self.http_client.aclose()
