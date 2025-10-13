"""
问题分类智能体
负责问题意图识别和知识库路由
"""
from typing import Dict, List, Any, Optional
import json
import re
from dataclasses import dataclass
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ClassificationResult:
    """分类结果"""
    diagnosis_type: str
    target_category: str
    parameters: Dict[str, Any]
    confidence: float
    reasoning: str
    suggested_agent: str


@dataclass
class RoutingInfo:
    """路由信息"""
    target_agent: str
    knowledge_category: str
    search_parameters: Dict[str, Any]
    routing_priority: int


class IntentAnalysisModule:
    """意图分析模块"""
    
    def __init__(self, llm_service=None):
        self.llm_service = llm_service
        
        # 品牌域名映射表
        self.brand_mapping = {
            "百度": "baidu.com",
            "谷歌": "google.com",
            "淘宝": "taobao.com",
            "淘宝网": "taobao.com",
            "京东": "jd.com",
            "微博": "weibo.com",
            "知乎": "zhihu.com",
            "B站": "bilibili.com",
            "哔哩哔哩": "bilibili.com",
            "腾讯": "qq.com",
            "阿里": "alibaba.com",
            "网易": "163.com"
        }
        
    async def analyze_intent(self, problem_description: str) -> ClassificationResult:
        """分析问题意图"""
        # 规则化分类
        classification = self._rule_based_classification(problem_description)
        
        # 如果使用LLM服务，可以增强分析
        if self.llm_service and classification.confidence < 0.8:
            classification = await self._llm_enhanced_classification(
                problem_description, 
                classification
            )
        
        return classification
    
    def _rule_based_classification(self, description: str) -> ClassificationResult:
        """基于规则的分类"""
        # 优先级1: 检查域名/URL特征 → website_access
        domain = self._extract_domain(description)
        if domain:
            return ClassificationResult(
                diagnosis_type="website_access",
                target_category="DIAGNOSIS_KNOWLEDGE",
                parameters={"domain": domain},
                confidence=0.95,
                reasoning=f"问题描述包含域名'{domain}'和访问相关问题，符合网站访问故障诊断",
                suggested_agent="diagnosis_agent"
            )
        
        # 优先级2: 检查IP地址特征 → network_connectivity
        ip_address = self._extract_ip_address(description)
        if ip_address:
            return ClassificationResult(
                diagnosis_type="network_connectivity",
                target_category="DIAGNOSIS_KNOWLEDGE",
                parameters={"target": ip_address},
                confidence=0.90,
                reasoning=f"问题描述包含IP地址'{ip_address}'，符合网络连通性诊断",
                suggested_agent="diagnosis_agent"
            )
        
        # 优先级3: 检查服务/端口特征 → service_health
        service_info = self._extract_service_info(description)
        if service_info:
            return ClassificationResult(
                diagnosis_type="service_health",
                target_category="DIAGNOSIS_KNOWLEDGE",
                parameters=service_info,
                confidence=0.85,
                reasoning=f"问题描述包含服务或端口信息，符合服务健康检查",
                suggested_agent="diagnosis_agent"
            )
        
        # 默认: general_diagnosis
        return ClassificationResult(
            diagnosis_type="general_diagnosis",
            target_category="CLASSIFICATION_KNOWLEDGE",
            parameters={},
            confidence=0.50,
            reasoning="问题描述不够明确，需要进一步澄清",
            suggested_agent="classification_agent"
        )
    
    def _extract_domain(self, description: str) -> Optional[str]:
        """提取域名"""
        # 1. URL格式提取
        url_pattern = r'https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        url_match = re.search(url_pattern, description)
        if url_match:
            return url_match.group(1)
        
        # 2. 域名格式提取
        domain_pattern = r'\b([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b'
        domain_match = re.search(domain_pattern, description)
        if domain_match:
            domain = domain_match.group(0)
            # 排除IP地址
            if not re.match(r'^\d+\.\d+\.\d+\.\d+$', domain):
                return domain
        
        # 3. 品牌名称映射
        for brand, domain in self.brand_mapping.items():
            if brand in description:
                return domain
        
        return None
    
    def _extract_ip_address(self, description: str) -> Optional[str]:
        """提取IP地址"""
        # IPv4地址提取
        ipv4_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        match = re.search(ipv4_pattern, description)
        if match:
            ip = match.group(0)
            # 验证IP地址有效性
            parts = ip.split('.')
            if all(0 <= int(part) <= 255 for part in parts):
                return ip
        return None
    
    def _extract_service_info(self, description: str) -> Optional[Dict[str, Any]]:
        """提取服务信息"""
        service_info = {}
        
        # 服务名称检测
        service_keywords = {
            "mysql": "mysql",
            "postgresql": "postgresql",
            "postgres": "postgresql",
            "redis": "redis",
            "nginx": "nginx",
            "apache": "apache",
            "ssh": "ssh",
            "http": "http",
            "https": "https",
            "ftp": "ftp",
            "dns": "dns",
            "数据库": "database"
        }
        
        description_lower = description.lower()
        for keyword, service_name in service_keywords.items():
            if keyword in description_lower:
                service_info["service_name"] = service_name
                break
        
        # 端口号提取
        port_pattern = r'\b(\d{1,5})端口\b|\b端口\s*(\d{1,5})\b|:(\d{1,5})\b'
        port_match = re.search(port_pattern, description)
        if port_match:
            port = int(next(g for g in port_match.groups() if g))
            if 1 <= port <= 65535:
                service_info["port"] = port
        
        return service_info if service_info else None
    
    async def _llm_enhanced_classification(
        self, 
        description: str, 
        initial_classification: ClassificationResult
    ) -> ClassificationResult:
        """使用LLM增强分类"""
        if not self.llm_service:
            return initial_classification
        
        try:
            # 构建分类提示词
            prompt = self._build_classification_prompt(description, initial_classification)
            
            # 调用LLM
            response = await self.llm_service.chat(prompt)
            
            # 解析LLM响应
            enhanced_result = self._parse_llm_response(response, initial_classification)
            
            return enhanced_result
            
        except Exception as e:
            logger.error(f"LLM分类增强失败: {e}")
            return initial_classification
    
    def _build_classification_prompt(
        self, 
        description: str, 
        initial: ClassificationResult
    ) -> str:
        """构建分类提示词"""
        return f"""你是一个智能问题分类专家。请分析用户的问题描述并进行分类。

问题描述: {description}

初步分析结果:
- 诊断类型: {initial.diagnosis_type}
- 置信度: {initial.confidence}
- 提取参数: {initial.parameters}

请严格按照以下JSON格式输出分类结果:
{{
    "diagnosis_type": "website_access|network_connectivity|service_health|general_diagnosis",
    "parameters": {{}},
    "confidence": 0.0-1.0,
    "reasoning": "分类理由"
}}

分类规则:
1. website_access: 问题涉及域名或URL访问
2. network_connectivity: 问题涉及IP地址连通性
3. service_health: 问题涉及服务或端口检查
4. general_diagnosis: 问题描述不明确

请输出JSON结果:"""
    
    def _parse_llm_response(
        self, 
        response: str, 
        fallback: ClassificationResult
    ) -> ClassificationResult:
        """解析LLM响应"""
        try:
            # 提取JSON部分
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if not json_match:
                return fallback
            
            result = json.loads(json_match.group(0))
            
            return ClassificationResult(
                diagnosis_type=result.get("diagnosis_type", fallback.diagnosis_type),
                target_category=self._map_type_to_category(result.get("diagnosis_type")),
                parameters=result.get("parameters", fallback.parameters),
                confidence=float(result.get("confidence", fallback.confidence)),
                reasoning=result.get("reasoning", fallback.reasoning),
                suggested_agent=self._map_type_to_agent(result.get("diagnosis_type"))
            )
            
        except Exception as e:
            logger.error(f"解析LLM响应失败: {e}")
            return fallback
    
    def _map_type_to_category(self, diagnosis_type: str) -> str:
        """映射诊断类型到知识库分类"""
        mapping = {
            "website_access": "DIAGNOSIS_KNOWLEDGE",
            "network_connectivity": "DIAGNOSIS_KNOWLEDGE",
            "service_health": "DIAGNOSIS_KNOWLEDGE",
            "general_diagnosis": "CLASSIFICATION_KNOWLEDGE"
        }
        return mapping.get(diagnosis_type, "CLASSIFICATION_KNOWLEDGE")
    
    def _map_type_to_agent(self, diagnosis_type: str) -> str:
        """映射诊断类型到目标智能体"""
        mapping = {
            "website_access": "diagnosis_agent",
            "network_connectivity": "diagnosis_agent",
            "service_health": "diagnosis_agent",
            "general_diagnosis": "classification_agent"
        }
        return mapping.get(diagnosis_type, "classification_agent")


class ClassificationAgent(BaseAgent):
    """问题分类智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="classification_agent",
            role=AgentRole.COORDINATOR,  # 使用现有的COORDINATOR角色
            name="问题分类智能体",
            description="负责问题意图识别和知识库路由"
        )
        
        # 初始化意图分析模块
        self.intent_analyzer = IntentAnalysisModule(self.llm_service)
        
        # 注册消息处理器
        self.register_message_handler("classification_request", self._handle_classification_request)
        self.register_message_handler("problem_analysis", self._handle_problem_analysis)
        
        # 注册任务处理器
        self.register_task_processor("classify_problem", self._classify_problem_task)
        self.register_task_processor("route_to_agent", self._route_to_agent_task)
        
        logger.info("分类智能体初始化完成")
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        try:
            # 提取问题描述
            problem_description = message.content
            
            # 执行分类分析
            classification_result = await self.intent_analyzer.analyze_intent(problem_description)
            
            # 构建响应
            response = AgentMessage(
                id=f"response_{message.id}",
                sender=self.agent_id,
                receiver=message.sender,
                content=f"问题已分类: {classification_result.diagnosis_type}",
                message_type="classification_response",
                metadata={
                    "classification_result": {
                        "diagnosis_type": classification_result.diagnosis_type,
                        "target_category": classification_result.target_category,
                        "parameters": classification_result.parameters,
                        "confidence": classification_result.confidence,
                        "reasoning": classification_result.reasoning,
                        "suggested_agent": classification_result.suggested_agent
                    }
                },
                timestamp=message.timestamp
            )
            
            logger.info(
                "问题分类完成",
                diagnosis_type=classification_result.diagnosis_type,
                confidence=classification_result.confidence,
                suggested_agent=classification_result.suggested_agent
            )
            
            return response
            
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
            return AgentMessage(
                id=f"error_{message.id}",
                sender=self.agent_id,
                receiver=message.sender,
                content=f"分类失败: {str(e)}",
                message_type="error",
                metadata={"error": str(e)},
                timestamp=message.timestamp
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_type = task.name
        
        if task_type == "classify_problem":
            return await self._classify_problem_task(task)
        elif task_type == "route_to_agent":
            return await self._route_to_agent_task(task)
        else:
            raise ValueError(f"未知任务类型: {task_type}")
    
    async def _handle_classification_request(self, message: AgentMessage) -> AgentMessage:
        """处理分类请求"""
        return await self.process_message(message)
    
    async def _handle_problem_analysis(self, message: AgentMessage) -> AgentMessage:
        """处理问题分析"""
        return await self.process_message(message)
    
    async def _classify_problem_task(self, task: AgentTask) -> Dict[str, Any]:
        """分类问题任务"""
        problem_description = task.input_data.get("problem_description", "")
        
        classification_result = await self.intent_analyzer.analyze_intent(problem_description)
        
        return {
            "diagnosis_type": classification_result.diagnosis_type,
            "target_category": classification_result.target_category,
            "parameters": classification_result.parameters,
            "confidence": classification_result.confidence,
            "reasoning": classification_result.reasoning,
            "suggested_agent": classification_result.suggested_agent
        }
    
    async def _route_to_agent_task(self, task: AgentTask) -> Dict[str, Any]:
        """路由到智能体任务"""
        classification_data = task.input_data.get("classification_result", {})
        
        routing_info = RoutingInfo(
            target_agent=classification_data.get("suggested_agent", "diagnosis_agent"),
            knowledge_category=classification_data.get("target_category", "DIAGNOSIS_KNOWLEDGE"),
            search_parameters=classification_data.get("parameters", {}),
            routing_priority=1
        )
        
        return {
            "target_agent": routing_info.target_agent,
            "knowledge_category": routing_info.knowledge_category,
            "search_parameters": routing_info.search_parameters,
            "routing_priority": routing_info.routing_priority
        }
    
    def route_to_knowledge_base(self, classification_result: ClassificationResult) -> RoutingInfo:
        """生成知识库路由信息"""
        return RoutingInfo(
            target_agent=classification_result.suggested_agent,
            knowledge_category=classification_result.target_category,
            search_parameters=classification_result.parameters,
            routing_priority=1 if classification_result.confidence > 0.8 else 2
        )
