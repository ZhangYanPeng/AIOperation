"""
接口映射智能体
负责将自然语言运维操作描述映射到技术API接口
"""
from typing import Dict, List, Any, Optional
import re
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask
from app.core.logging import get_logger

logger = get_logger(__name__)


class InterfaceMappingAgent(BaseAgent):
    """接口映射智能体 - 建立运维操作与技术接口的桥梁"""
    
    def __init__(self):
        super().__init__(
            agent_id="interface_mapping_agent",
            role=AgentRole.ANALYSIS,
            name="接口映射专家",
            description="将运维操作描述映射到对应的技术API接口"
        )
        
        # 注册消息处理器
        self.register_message_handler("mapping_request", self._handle_mapping_request)
        self.register_message_handler("parameter_extraction_request", self._handle_parameter_extraction_request)
        
        # 注册任务处理器
        self.register_task_processor("find_interface", self._find_interface_task)
        self.register_task_processor("extract_parameters", self._extract_parameters_task)
        
        # 映射表缓存
        self.mapping_table = None
        self.last_load_time = None
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        await self.receive_message(message)
        
        if message.message_type == "mapping_request":
            return await self._handle_mapping_request(message)
        elif message.message_type == "parameter_extraction_request":
            return await self._handle_parameter_extraction_request(message)
        else:
            response_content = "正在处理映射请求..."
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="mapping_response"
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_name = task.name
        
        if task_name == "find_interface":
            return await self._find_interface_task(task)
        elif task_name == "extract_parameters":
            return await self._extract_parameters_task(task)
        else:
            raise ValueError(f"Unknown task: {task_name}")
    
    async def _handle_mapping_request(self, message: AgentMessage) -> AgentMessage:
        """处理接口映射请求"""
        operation_description = message.content
        context = message.metadata.get("context", {})
        
        logger.info(
            "🔍 [接口映射智能体] 处理映射请求",
            operation=operation_description[:100]
        )
        
        try:
            # 查找匹配的接口
            mapping_result = await self._find_interface(operation_description, context)
            
            if mapping_result.get("found"):
                response_content = f"找到匹配接口: {mapping_result['api_identifier']}"
                logger.info(
                    "✅ [接口映射智能体] 成功找到接口映射",
                    api_identifier=mapping_result['api_identifier'],
                    confidence=mapping_result.get('confidence', 0)
                )
            else:
                response_content = "未找到对应接口，该操作需要人工执行"
                logger.info("ℹ️ [接口映射智能体] 未找到接口映射，标记为人工操作")
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="mapping_response",
                metadata={"mapping_result": mapping_result}
            )
            
        except Exception as e:
            logger.error("接口映射失败", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"接口映射失败: {str(e)}",
                message_type="mapping_response",
                metadata={"error": str(e), "success": False}
            )
    
    async def _handle_parameter_extraction_request(self, message: AgentMessage) -> AgentMessage:
        """处理参数提取请求"""
        api_identifier = message.metadata.get("api_identifier")
        context = message.metadata.get("context", {})
        user_input = message.content
        
        logger.info(
            "🔧 [接口映射智能体] 处理参数提取请求",
            api=api_identifier
        )
        
        try:
            # 提取参数
            parameters = await self._extract_parameters(api_identifier, user_input, context)
            
            response_content = f"成功提取参数: {len(parameters)} 个"
            logger.info(
                "✅ [接口映射智能体] 参数提取完成",
                api=api_identifier,
                param_count=len(parameters)
            )
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="parameter_extraction_response",
                metadata={"parameters": parameters}
            )
            
        except Exception as e:
            logger.error("参数提取失败", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"参数提取失败: {str(e)}",
                message_type="parameter_extraction_response",
                metadata={"error": str(e), "success": False}
            )
    
    async def _load_mapping_table(self) -> Dict[str, Any]:
        """从知识库加载映射表"""
        if self.mapping_table is not None:
            # 使用缓存的映射表
            return self.mapping_table
        
        logger.info("📚 [接口映射智能体] 加载映射表")
        
        try:
            # 调用知识智能体获取映射文档
            if "knowledge_agent" in self.collaborators:
                knowledge_response = await self.request_collaboration(
                    target_agent_id="knowledge_agent",
                    task_description="获取接口映射文档",
                    input_data={"document_name": "action_to_api_mapping.md"}
                )
                
                mapping_doc_content = knowledge_response.get("document_content", "")
                if mapping_doc_content:
                    # 解析映射文档
                    self.mapping_table = await self._parse_mapping_document(mapping_doc_content)
                    logger.info(
                        "✅ [接口映射智能体] 映射表加载成功",
                        mappings_count=len(self.mapping_table.get("mappings", []))
                    )
                    return self.mapping_table
            
            # 如果无法从知识库加载，使用内置映射
            logger.warning("⚠️ [接口映射智能体] 无法从知识库加载，使用内置映射表")
            self.mapping_table = self._get_builtin_mapping_table()
            return self.mapping_table
            
        except Exception as e:
            logger.error("加载映射表失败", error=str(e))
            # 降级使用内置映射表
            self.mapping_table = self._get_builtin_mapping_table()
            return self.mapping_table
    
    def _get_builtin_mapping_table(self) -> Dict[str, Any]:
        """获取内置映射表（基于映射文档的硬编码版本，仅用于降级）"""
        return {
            "version": "1.0",
            "mappings": [
                {
                    "operation_id": "dns_resolve",
                    "operation_description": "验证域名能否正确解析为IP地址",
                    "operation_keywords": ["域名解析", "DNS解析", "解析测试", "域名查询", "DNS验证"],
                    "api_identifier": "dns_resolve",
                    "api_doc_location": "network_management_api.md#DNS域名解析",
                    "automation_support": "完全自动",
                    "parameter_mapping": {
                        "domain": {
                            "business_concept": "用户提供的域名",
                            "extraction_rule": "从用户问题描述中提取域名（正则匹配）",
                            "rule_type": "user_input",
                            "extraction_pattern": r"(?:www\.)?([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}"
                        },
                        "dns_server": {
                            "business_concept": "DNS服务器",
                            "extraction_rule": "使用系统默认DNS",
                            "rule_type": "default",
                            "default_value": "auto"
                        },
                        "record_type": {
                            "business_concept": "查询类型",
                            "extraction_rule": "默认A记录",
                            "rule_type": "default",
                            "default_value": "A"
                        },
                        "timeout": {
                            "business_concept": "超时时间",
                            "extraction_rule": "默认5秒",
                            "rule_type": "default",
                            "default_value": 5
                        }
                    },
                    "return_mapping": {
                        "primary_ip": {
                            "technical_path": "data.records[0]",
                            "business_concept": "主IP地址",
                            "purpose": "用于后续连通性测试",
                            "context_key": "primary_ip"
                        },
                        "dns_status": {
                            "technical_path": "data.status",
                            "business_concept": "解析状态",
                            "purpose": "判断操作成功或失败",
                            "context_key": "dns_status"
                        }
                    }
                },
                {
                    "operation_id": "ping_test",
                    "operation_description": "测试到目标IP地址的网络连通性",
                    "operation_keywords": ["网络测试", "ping测试", "连通性检查", "网络连接", "ping检测"],
                    "api_identifier": "ping_test",
                    "api_doc_location": "network_management_api.md#PING连通性测试",
                    "automation_support": "完全自动",
                    "parameter_mapping": {
                        "target": {
                            "business_concept": "目标IP地址",
                            "extraction_rule": "从上一步的主IP地址提取",
                            "rule_type": "context_ref",
                            "context_path": "extracted_info.primary_ip"
                        },
                        "count": {
                            "business_concept": "测试次数",
                            "extraction_rule": "默认5次",
                            "rule_type": "default",
                            "default_value": 5
                        },
                        "timeout": {
                            "business_concept": "超时时间",
                            "extraction_rule": "默认3秒",
                            "rule_type": "default",
                            "default_value": 3
                        }
                    },
                    "return_mapping": {
                        "connectivity_status": {
                            "technical_path": "data.status",
                            "business_concept": "连通状态",
                            "purpose": "判断网络是否畅通",
                            "context_key": "connectivity_status"
                        },
                        "packet_loss_rate": {
                            "technical_path": "data.statistics.packet_loss_rate",
                            "business_concept": "丢包率",
                            "purpose": "评估网络质量",
                            "context_key": "packet_loss_rate"
                        }
                    }
                },
                {
                    "operation_id": "http_check",
                    "operation_description": "检查Web服务的HTTP响应状态",
                    "operation_keywords": ["HTTP检查", "Web服务检测", "网站测试", "HTTP测试", "Web检查"],
                    "api_identifier": "http_check",
                    "api_doc_location": "network_management_api.md#HTTP服务检测",
                    "automation_support": "完全自动",
                    "parameter_mapping": {
                        "url": {
                            "business_concept": "目标URL",
                            "extraction_rule": "从域名或IP构造URL",
                            "rule_type": "computed",
                            "computation_formula": "construct_http_url(context)"
                        },
                        "method": {
                            "business_concept": "请求方法",
                            "extraction_rule": "默认GET",
                            "rule_type": "default",
                            "default_value": "GET"
                        },
                        "timeout": {
                            "business_concept": "超时时间",
                            "extraction_rule": "默认10秒",
                            "rule_type": "default",
                            "default_value": 10
                        }
                    },
                    "return_mapping": {
                        "http_status_code": {
                            "technical_path": "data.http_status",
                            "business_concept": "HTTP状态码",
                            "purpose": "判断服务可用性",
                            "context_key": "http_status_code"
                        }
                    }
                }
            ]
        }
    
    async def _parse_mapping_document(self, document_content: str) -> Dict[str, Any]:
        """解析映射文档（从Markdown提取结构化数据）"""
        # TODO: 实现完整的Markdown解析逻辑
        # 当前简化实现，直接使用内置映射表
        return self._get_builtin_mapping_table()
    
    async def _find_interface(self, operation_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """查找操作描述对应的API接口"""
        logger.info(
            "🔍 [接口映射智能体] 开始查找接口",
            operation=operation_description[:100]
        )
        
        # 加载映射表
        mapping_table = await self._load_mapping_table()
        mappings = mapping_table.get("mappings", [])
        
        # 提取操作描述中的关键词
        operation_keywords = self._extract_keywords(operation_description)
        logger.info(
            "🔑 [接口映射智能体] 提取到的关键词",
            keywords=operation_keywords
        )
        
        # 匹配算法
        best_match = None
        best_score = 0.0
        
        for mapping in mappings:
            score = self._calculate_match_score(
                operation_description,
                operation_keywords,
                mapping,
                context
            )
            
            if score > best_score:
                best_score = score
                best_match = mapping
        
        # 判断是否找到足够好的匹配
        if best_match and best_score >= 0.5:  # 相似度阈值50%
            logger.info(
                "✅ [接口映射智能体] 找到匹配",
                api=best_match['api_identifier'],
                score=best_score
            )
            return {
                "found": True,
                "api_identifier": best_match["api_identifier"],
                "api_doc_location": best_match.get("api_doc_location", ""),
                "automation_support": best_match.get("automation_support", "完全自动"),
                "parameter_mapping": best_match.get("parameter_mapping", {}),
                "return_mapping": best_match.get("return_mapping", {}),
                "confidence": best_score,
                "matched_operation": best_match["operation_description"]
            }
        else:
            logger.info(
                "ℹ️ [接口映射智能体] 未找到匹配",
                best_score=best_score
            )
            return {
                "found": False,
                "reason": "未找到匹配的接口映射",
                "confidence": 0.0,
                "suggestion": "该操作可能需要人工执行"
            }
    
    def _extract_keywords(self, text: str) -> List[str]:
        """从文本中提取关键词"""
        # 简单的关键词提取（可以扩展为更复杂的NLP处理）
        keywords = []
        
        # 常见的网络诊断关键词
        keyword_patterns = [
            "域名", "DNS", "解析", "ping", "连通", "HTTP", "网站", 
            "端口", "路由", "traceroute", "设备", "状态"
        ]
        
        for pattern in keyword_patterns:
            if pattern in text:
                keywords.append(pattern)
        
        return keywords
    
    def _calculate_match_score(
        self,
        operation_description: str,
        operation_keywords: List[str],
        mapping: Dict[str, Any],
        context: Dict[str, Any]
    ) -> float:
        """计算匹配分数"""
        score = 0.0
        
        # 1. 精确匹配（权重40%）
        if operation_description in mapping.get("operation_description", ""):
            score += 0.4
        elif mapping.get("operation_description", "") in operation_description:
            score += 0.3
        
        # 2. 关键词匹配（权重40%）
        mapping_keywords = mapping.get("operation_keywords", [])
        if mapping_keywords:
            matched_keywords = set(operation_keywords) & set(mapping_keywords)
            keyword_score = len(matched_keywords) / max(len(mapping_keywords), 1)
            score += 0.4 * keyword_score
        
        # 3. 上下文约束（权重20%）
        # 根据当前诊断阶段和上下文信息调整分数
        context_score = self._calculate_context_score(mapping, context)
        score += 0.2 * context_score
        
        return min(score, 1.0)
    
    def _calculate_context_score(self, mapping: Dict[str, Any], context: Dict[str, Any]) -> float:
        """基于上下文计算分数"""
        score = 0.5  # 默认中等分数
        
        # 检查依赖关系
        parameter_mapping = mapping.get("parameter_mapping", {})
        
        # 如果需要context_ref类型的参数，检查上下文是否包含
        for param_name, param_config in parameter_mapping.items():
            if param_config.get("rule_type") == "context_ref":
                context_path = param_config.get("context_path", "")
                if self._check_context_path_exists(context, context_path):
                    score += 0.3
                else:
                    score -= 0.2
        
        return max(0.0, min(score, 1.0))
    
    def _check_context_path_exists(self, context: Dict[str, Any], path: str) -> bool:
        """检查上下文路径是否存在"""
        if not path or not context:
            return False
        
        parts = path.split(".")
        current = context
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return False
        
        return True
    
    async def _extract_parameters(
        self,
        api_identifier: str,
        user_input: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """根据映射规则提取参数"""
        logger.info(
            "🔧 [接口映射智能体] 开始提取参数",
            api=api_identifier
        )
        
        # 加载映射表
        mapping_table = await self._load_mapping_table()
        mappings = mapping_table.get("mappings", [])
        
        # 查找对应的映射
        mapping = None
        for m in mappings:
            if m.get("api_identifier") == api_identifier:
                mapping = m
                break
        
        if not mapping:
            logger.error("未找到API映射", api=api_identifier)
            return {}
        
        parameter_mapping = mapping.get("parameter_mapping", {})
        extracted_params = {}
        
        # 按规则类型提取每个参数
        for param_name, param_config in parameter_mapping.items():
            rule_type = param_config.get("rule_type")
            
            try:
                if rule_type == "user_input":
                    # 从用户输入中提取
                    value = self._extract_from_user_input(param_config, user_input)
                elif rule_type == "context_ref":
                    # 从上下文中引用
                    value = self._extract_from_context(param_config, context)
                elif rule_type == "default":
                    # 使用默认值
                    value = param_config.get("default_value")
                elif rule_type == "computed":
                    # 计算值
                    value = await self._compute_parameter_value(param_config, user_input, context)
                else:
                    logger.warning(f"未知的规则类型: {rule_type}")
                    continue
                
                if value is not None:
                    extracted_params[param_name] = value
                    logger.info(
                        f"✅ [接口映射智能体] 提取参数",
                        param=param_name,
                        value=str(value)[:50],
                        rule_type=rule_type
                    )
                    
            except Exception as e:
                logger.error(f"提取参数失败", param=param_name, error=str(e))
        
        return extracted_params
    
    def _extract_from_user_input(self, param_config: Dict[str, Any], user_input: str) -> Optional[Any]:
        """从用户输入中提取参数"""
        extraction_pattern = param_config.get("extraction_pattern")
        
        if extraction_pattern:
            matches = re.findall(extraction_pattern, user_input)
            if matches:
                # 返回第一个匹配
                match = matches[0]
                if isinstance(match, tuple):
                    # 如果是分组匹配，拼接所有组
                    return ''.join(match)
                return match
        
        return None
    
    def _extract_from_context(self, param_config: Dict[str, Any], context: Dict[str, Any]) -> Optional[Any]:
        """从上下文中提取参数"""
        context_path = param_config.get("context_path", "")
        
        if not context_path:
            return None
        
        parts = context_path.split(".")
        current = context
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        
        return current
    
    async def _compute_parameter_value(
        self,
        param_config: Dict[str, Any],
        user_input: str,
        context: Dict[str, Any]
    ) -> Optional[Any]:
        """计算参数值"""
        computation_formula = param_config.get("computation_formula", "")
        
        # 处理特定的计算公式
        if computation_formula == "construct_http_url(context)":
            return self._construct_http_url(user_input, context)
        
        # 可以扩展更多计算逻辑
        return None
    
    def _construct_http_url(self, user_input: str, context: Dict[str, Any]) -> Optional[str]:
        """构造HTTP URL"""
        # 优先从用户输入提取完整URL
        url_pattern = r'https?://[^\s]+'
        matches = re.findall(url_pattern, user_input)
        if matches:
            return matches[0]
        
        # 从上下文提取target或primary_ip
        extracted_info = context.get("extracted_info", {})
        target = extracted_info.get("target") or extracted_info.get("primary_ip")
        
        if target:
            return f"http://{target}"
        
        # 从上下文提取domain
        domain = extracted_info.get("domain")
        if domain:
            return f"http://{domain}"
        
        return None
    
    # 任务处理器实现
    async def _find_interface_task(self, task: AgentTask) -> Dict[str, Any]:
        """查找接口任务"""
        input_data = task.input_data
        operation_description = input_data.get("operation_description", "")
        context = input_data.get("context", {})
        
        result = await self._find_interface(operation_description, context)
        return result
    
    async def _extract_parameters_task(self, task: AgentTask) -> Dict[str, Any]:
        """提取参数任务"""
        input_data = task.input_data
        api_identifier = input_data.get("api_identifier", "")
        user_input = input_data.get("user_input", "")
        context = input_data.get("context", {})
        
        parameters = await self._extract_parameters(api_identifier, user_input, context)
        return {"parameters": parameters}
