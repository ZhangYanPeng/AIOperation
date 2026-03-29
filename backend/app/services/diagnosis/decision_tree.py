"""
动态决策树系统 - 完全基于知识库驱动的诊断流程决策引擎

核心设计理念:
1. 零硬编码决策逻辑 - 所有决策规则来自知识库
2. 基于Ollama的智能决策 - 利用大模型理解自然语言规则
3. 支持条件分支和步骤跳转 - 动态生成诊断路径
4. 上下文感知决策 - 基于执行历史和当前状态
"""

import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class DynamicDecisionTree:
    """
    动态决策树引擎 - 增强版
    
    完全基于知识库的诊断流程决策系统，通过Ollama理解自然语言规则，
    动态决定下一步操作、参数传递和分支跳转。
    
    新增特性:
    - 多层决策逻辑支持
    - 条件组合评估
    - 动态分支跳转
    - 决策理由可解释性
    """
    
    def __init__(
        self,
        knowledge_base_client,
        ollama_client,
        context_manager
    ):
        """
        初始化动态决策树
        
        Args:
            knowledge_base_client: 知识库检索客户端
            ollama_client: Ollama AI客户端
            context_manager: 上下文管理器
        """
        self.kb_client = knowledge_base_client
        self.ollama_client = ollama_client
        self.context_manager = context_manager
        
        # 决策规则缓存
        self._flow_knowledge_cache = {}
        self._decision_rules_cache = {}
        
        # 决策统计
        self._decision_stats = {
            "total_decisions": 0,
            "successful_decisions": 0,
            "cache_hits": 0
        }
        
    async def decide_next_step(
        self,
        current_step: str,
        step_result: Dict[str, Any],
        context: Dict[str, Any],
        diagnosis_type: str = "website_access"
    ) -> Dict[str, Any]:
        """
        决定下一步操作 - 增强版
        
        实现多层决策逻辑:
        1. 从知识库检索诊断流程规则
        2. 提取当前步骤的决策分支信息
        3. 使用Ollama基于step_result和context评估条件
        4. 支持复杂条件组合和动态分支跳转
        5. 返回下一步操作、参数和诊断路径
        
        Args:
            current_step: 当前执行的步骤名称(如"第一步: 域名解析验证")
            step_result: 当前步骤的执行结果
            context: 当前诊断上下文
            diagnosis_type: 诊断类型(如"website_access")
            
        Returns:
            {
                "next_step": "第二步: 网络连通性测试",
                "parameters": {"target": "8.8.8.8"},
                "reason": "DNS解析成功,获得IP地址8.8.8.8",
                "branch": "分支A",
                "is_final": False,
                "diagnosis_path": ["第一步", "第二步"],
                "confidence": 0.95,
                "alternative_paths": [...]
            }
        """
        decision_start_time = datetime.now()
        self._decision_stats["total_decisions"] += 1
        
        try:
            logger.info(f"开始决策: current_step={current_step}, diagnosis_type={diagnosis_type}")
            
            # 1. 从知识库检索诊断流程规则(支持缓存)
            flow_knowledge = await self._retrieve_enhanced_flow_knowledge(
                diagnosis_type=diagnosis_type,
                current_step=current_step,
                context=context
            )
            
            if not flow_knowledge:
                logger.error(f"未找到诊断流程知识: {diagnosis_type}")
                return self._build_error_decision("未找到诊断流程规则")
            
            # 2. 提取当前步骤的决策分支规则
            decision_rules = await self._extract_enhanced_decision_rules(
                flow_knowledge=flow_knowledge,
                current_step=current_step,
                context=context
            )
            
            # 3. 使用Ollama进行多层决策评估
            decision = await self._multi_layer_decision_evaluation(
                current_step=current_step,
                step_result=step_result,
                context=context,
                decision_rules=decision_rules,
                diagnosis_type=diagnosis_type
            )
            
            # 4. 参数映射和验证
            if decision.get("next_step") and decision.get("next_step") not in ["诊断结束", "error_analysis"]:
                parameters = await self.context_manager.map_parameters(
                    source_step=current_step,
                    source_result=step_result,
                    target_step=decision["next_step"]
                )
                decision["parameters"] = parameters
                
                # 参数验证
                validation_result = await self._validate_parameters(parameters, decision["next_step"])
                if not validation_result["valid"]:
                    logger.warning(f"参数验证失败: {validation_result['reason']}")
                    decision["parameter_warnings"] = validation_result["warnings"]
            
            # 5. 更新诊断路径和统计
            diagnosis_path = context.get("diagnosis_path", [])
            if current_step not in diagnosis_path:
                diagnosis_path.append(current_step)
            decision["diagnosis_path"] = diagnosis_path
            
            # 6. 计算决策统计
            decision_duration = (datetime.now() - decision_start_time).total_seconds()
            decision["decision_time_ms"] = decision_duration * 1000
            decision["decision_id"] = f"decision_{int(decision_start_time.timestamp())}"
            
            self._decision_stats["successful_decisions"] += 1
            
            logger.info(f"决策完成: next_step={decision.get('next_step')}, "
                       f"branch={decision.get('branch')}, confidence={decision.get('confidence', 0)}")
            
            return decision
            
        except Exception as e:
            logger.error(f"决策下一步失败: {e}", exc_info=True)
            return self._build_error_decision(str(e))
    
    async def _retrieve_flow_knowledge(
        self,
        diagnosis_type: str,
        current_step: str
    ) -> str:
        """
        从知识库检索诊断流程规则
        
        Args:
            diagnosis_type: 诊断类型
            current_step: 当前步骤
            
        Returns:
            知识库文档内容(Markdown格式)
        """
        try:
            # 构造检索查询
            query = f"诊断流程 {diagnosis_type} {current_step} 决策分支"
            
            # 从知识库检索
            results = await self.kb_client.search(
                query=query,
                collection_name="diagnosis_flows",
                top_k=3
            )
            
            if not results or len(results) == 0:
                logger.warning(f"未找到流程知识: {query}")
                return ""
            
            # 合并检索结果
            knowledge_parts = []
            for result in results:
                content = result.get("content", "")
                if content:
                    knowledge_parts.append(content)
            
            return "\n\n".join(knowledge_parts)
            
        except Exception as e:
            logger.error(f"检索流程知识失败: {e}", exc_info=True)
            return ""
    
    async def _extract_decision_rules(
        self,
        flow_knowledge: str,
        current_step: str
    ) -> str:
        """
        从流程知识中提取决策分支规则
        
        使用Ollama从自然语言流程文档中提取当前步骤的决策规则
        
        Args:
            flow_knowledge: 完整的流程知识文档
            current_step: 当前步骤名称
            
        Returns:
            当前步骤的决策规则(自然语言描述)
        """
        try:
            prompt = f"""
你是一个知识提取助手。请从以下诊断流程文档中,提取"{current_step}"的决策分支规则。

# 诊断流程文档
{flow_knowledge}

# 任务
请提取"{current_step}"的以下信息:
1. 所有可能的决策分支(分支A、分支B等)
2. 每个分支的触发条件
3. 每个分支对应的下一步操作
4. 需要传递的参数

# 输出格式
请以清晰的结构化方式输出,包含:
- 分支名称
- 触发条件(具体的判断逻辑)
- 下一步操作
- 参数传递规则
"""
            
            response = await self.ollama_client.generate(
                model="qwen2:7b",
                prompt=prompt,
                temperature=0.1
            )
            
            decision_rules = response.get("response", "")
            logger.debug(f"提取的决策规则:\n{decision_rules}")
            
            return decision_rules
            
        except Exception as e:
            logger.error(f"提取决策规则失败: {e}", exc_info=True)
            return ""
    
    async def _evaluate_decision_with_ollama(
        self,
        current_step: str,
        step_result: Dict[str, Any],
        context: Dict[str, Any],
        decision_rules: str
    ) -> Dict[str, Any]:
        """
        使用Ollama评估决策条件,确定下一步
        
        这是零硬编码的核心:所有决策逻辑由Ollama基于自然语言规则动态生成
        
        Args:
            current_step: 当前步骤
            step_result: 步骤执行结果
            context: 诊断上下文
            decision_rules: 决策规则(自然语言)
            
        Returns:
            {
                "next_step": "下一步名称",
                "branch": "分支标识",
                "reason": "决策理由",
                "is_final": False
            }
        """
        try:
            # 构造Ollama提示词
            prompt = f"""
你是一个智能诊断决策引擎。请基于以下信息决定下一步操作。

# 当前步骤
{current_step}

# 步骤执行结果
{json.dumps(step_result, ensure_ascii=False, indent=2)}

# 诊断上下文
{json.dumps(context, ensure_ascii=False, indent=2)}

# 决策规则
{decision_rules}

# 任务
根据上述决策规则,分析步骤执行结果,确定应该执行哪个分支,并给出下一步操作。

# 输出格式(必须是有效的JSON)
请严格按照以下JSON格式输出,不要包含任何其他文字:
{{
    "next_step": "下一步的完整名称,如'第二步: 网络连通性测试',如果诊断结束则为'诊断结束'",
    "branch": "匹配的分支标识,如'分支A'",
    "reason": "决策理由,简要说明为什么选择这个分支",
    "is_final": true或false,表示是否是最后一步
}}
"""
            
            response = await self.ollama_client.generate(
                model="qwen2:7b",
                prompt=prompt,
                temperature=0.1,
                format="json"
            )
            
            response_text = response.get("response", "")
            
            # 解析JSON响应
            try:
                decision = json.loads(response_text)
            except json.JSONDecodeError:
                # 如果直接解析失败,尝试提取JSON部分
                decision = self._extract_json_from_response(response_text)
            
            # 验证必需字段
            if not decision.get("next_step"):
                logger.error(f"Ollama决策缺少next_step字段: {decision}")
                return self._build_error_decision("决策响应格式错误")
            
            return decision
            
        except Exception as e:
            logger.error(f"Ollama决策评估失败: {e}", exc_info=True)
            return self._build_error_decision(str(e))
    
    def _extract_json_from_response(self, response_text: str) -> Dict[str, Any]:
        """
        从响应文本中提取JSON
        
        处理Ollama可能返回的各种格式
        """
        try:
            # 尝试找到JSON代码块
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_text = response_text[start:end].strip()
                return json.loads(json_text)
            
            # 尝试找到花括号包围的部分
            if "{" in response_text and "}" in response_text:
                start = response_text.find("{")
                end = response_text.rfind("}") + 1
                json_text = response_text[start:end]
                return json.loads(json_text)
            
            return {}
            
        except Exception as e:
            logger.error(f"提取JSON失败: {e}")
            return {}
    
    def _build_error_decision(self, error_message: str) -> Dict[str, Any]:
        """
        构造错误决策响应 - 移除硬编码的终止逻辑
        """
        return {
            "next_step": "error_analysis",  # 不直接终止，而是进入错误分析
            "branch": "error_branch",
            "reason": f"决策引擎异常: {error_message}",
            "is_final": False,  # 允许继续处理
            "error": error_message,
            "parameters": {"error_context": error_message},
            "diagnosis_path": [],
            "decision_method": "error_fallback"
        }
    
    async def get_initial_step(
        self,
        diagnosis_type: str,
        user_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        获取诊断流程的初始步骤
        
        Args:
            diagnosis_type: 诊断类型(如"website_access")
            user_input: 用户输入(如{"domain": "www.example.com"})
            
        Returns:
            {
                "step_name": "第一步: 域名解析验证",
                "api_endpoint": "/dns/resolve",
                "parameters": {"domain": "www.example.com"}
            }
        """
        try:
            # 从知识库检索初始步骤
            query = f"诊断流程 {diagnosis_type} 初始步骤 第一步"
            
            results = await self.kb_client.search(
                query=query,
                collection_name="diagnosis_flows",
                top_k=2
            )
            
            if not results:
                logger.error(f"未找到初始步骤: {diagnosis_type}")
                return None
            
            flow_knowledge = results[0].get("content", "")
            
            # 使用Ollama提取初始步骤信息
            prompt = f"""
你是一个知识提取助手。请从以下诊断流程文档中提取初始步骤信息。

# 诊断流程文档
{flow_knowledge}

# 用户输入
{json.dumps(user_input, ensure_ascii=False, indent=2)}

# 任务
请提取诊断流程的第一步信息,并基于用户输入构造初始参数。

# 输出格式(必须是有效的JSON)
{{
    "step_name": "第一步的完整名称",
    "api_endpoint": "对应的API端点路径",
    "parameters": {{"参数名": "参数值"}}
}}
"""
            
            response = await self.ollama_client.generate(
                model="qwen2:7b",
                prompt=prompt,
                temperature=0.1,
                format="json"
            )
            
            response_text = response.get("response", "")
            
            try:
                initial_step = json.loads(response_text)
            except json.JSONDecodeError:
                initial_step = self._extract_json_from_response(response_text)
            
            return initial_step
            
        except Exception as e:
            logger.error(f"获取初始步骤失败: {e}", exc_info=True)
            return None
