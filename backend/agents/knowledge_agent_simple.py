"""
简化版知识智能体 - 避免向量服务依赖
"""
import os
from typing import Dict, List, Any, Optional
import json
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.core.logging import get_logger

logger = get_logger(__name__)


class KnowledgeAgent(BaseAgent):
    """简化版知识智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="knowledge_agent",
            role=AgentRole.KNOWLEDGE,
            name="知识专家",
            description="专业的知识检索和推荐专家（简化版）"
        )
        self.knowledge_categories = {
            "troubleshooting": "故障诊断",
            "interfaces": "接口文档",
            "best_practices": "最佳实践",
            "case_studies": "案例研究"
        }
        
        # 注册消息处理器
        self.register_message_handler("knowledge_query", self._handle_knowledge_query)
        self.register_message_handler("interface_lookup", self._handle_interface_lookup)
        self.register_message_handler("case_search", self._handle_case_search)
        self.register_message_handler("knowledge_feedback", self._handle_knowledge_feedback)
        
        # 注册任务处理器
        self.register_task_processor("search_knowledge", self._search_knowledge_task)
        self.register_task_processor("get_interface_docs", self._get_interface_docs_task)
        self.register_task_processor("recommend_cases", self._recommend_cases_task)
        self.register_task_processor("evaluate_knowledge", self._evaluate_knowledge_task)
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        await self.receive_message(message)
        
        if message.message_type == "knowledge_query":
            return await self._handle_knowledge_query(message)
        elif message.message_type == "interface_lookup":
            return await self._handle_interface_lookup(message)
        elif message.message_type == "case_search":
            return await self._handle_case_search(message)
        elif message.message_type == "knowledge_feedback":
            return await self._handle_knowledge_feedback(message)
        else:
            response_content = "正在检索相关知识..."
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="knowledge_response"
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_name = task.name
        
        if task_name == "search_knowledge":
            return await self._search_knowledge_task(task)
        elif task_name == "get_interface_docs":
            return await self._get_interface_docs_task(task)
        elif task_name == "recommend_cases":
            return await self._recommend_cases_task(task)
        elif task_name == "evaluate_knowledge":
            return await self._evaluate_knowledge_task(task)
        else:
            raise ValueError(f"Unknown task: {task_name}")
    
    async def _handle_knowledge_query(self, message: AgentMessage) -> AgentMessage:
        """处理知识查询 - 简化版"""
        query = message.content
        
        # 模拟知识检索结果
        mock_results = [
            {
                "title": "CPU使用率过高问题排查",
                "content": "常见的CPU使用率过高的原因包括：1）进程占用过多资源 2）系统负载过大 3）内存不足导致频繁交换",
                "category": "troubleshooting",
                "relevance": 0.9
            },
            {
                "title": "系统性能监控最佳实践",
                "content": "建议使用top、htop、iotop等工具监控系统资源使用情况",
                "category": "best_practices",
                "relevance": 0.8
            }
        ]
        
        response_content = self._format_knowledge_results(mock_results)
        response_metadata = {
            "search_results": mock_results,
            "total_results": len(mock_results),
            "search_query": query,
            "retrieval_method": "mock_search"
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="knowledge_response",
            metadata=response_metadata
        )
    
    async def _handle_interface_lookup(self, message: AgentMessage) -> AgentMessage:
        """处理接口文档查找 - 简化版"""
        interface_name = message.content
        
        # 模拟接口文档
        response_content = f"接口文档查找功能暂不可用（简化版）：{interface_name}"
        response_metadata = {
            "interface_spec": None,
            "available": False,
            "mock": True
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="interface_response",
            metadata=response_metadata
        )
    
    async def _handle_case_search(self, message: AgentMessage) -> AgentMessage:
        """处理案例搜索 - 简化版"""
        query = message.content
        
        # 模拟案例搜索结果
        mock_cases = [
            {
                "title": "服务器CPU使用率过高案例",
                "description": "某电商网站在促销期间CPU使用率持续保持90%以上",
                "solution": "通过优化数据库查询和增加服务器实例解决",
                "relevance": 0.9
            }
        ]
        
        response_content = self._format_case_results(mock_cases)
        response_metadata = {
            "cases": mock_cases,
            "total_cases": len(mock_cases),
            "search_query": query,
            "mock": True
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="case_response",
            metadata=response_metadata
        )
    
    async def _handle_knowledge_feedback(self, message: AgentMessage) -> AgentMessage:
        """处理知识反馈 - 简化版"""
        feedback = message.metadata.get("feedback", {})
        
        response_content = "知识反馈已收到，感谢您的反馈"
        response_metadata = {
            "feedback_processed": True,
            "mock": True
        }
        
        return await self.send_message(
            receiver=message.sender,
            content=response_content,
            message_type="feedback_response",
            metadata=response_metadata
        )
    
    # 任务处理器实现
    async def _search_knowledge_task(self, task: AgentTask) -> Dict[str, Any]:
        """搜索知识任务 - 简化版"""
        query = task.input_data.get("query", "")
        
        return {
            "results": [
                {
                    "title": "模拟知识条目",
                    "content": f"关于'{query}'的相关知识",
                    "relevance": 0.8
                }
            ],
            "total_results": 1,
            "mock": True
        }
    
    async def _get_interface_docs_task(self, task: AgentTask) -> Dict[str, Any]:
        """获取接口文档任务 - 简化版"""
        return {
            "interface_docs": None,
            "available": False,
            "mock": True
        }
    
    async def _recommend_cases_task(self, task: AgentTask) -> Dict[str, Any]:
        """推荐案例任务 - 简化版"""
        return {
            "cases": [],
            "total_cases": 0,
            "mock": True
        }
    
    async def _evaluate_knowledge_task(self, task: AgentTask) -> Dict[str, Any]:
        """评估知识任务 - 简化版"""
        return {
            "evaluation": "模拟评估结果",
            "score": 0.8,
            "mock": True
        }
    
    def _format_knowledge_results(self, results: List[Dict[str, Any]]) -> str:
        """格式化知识结果"""
        if not results:
            return "未找到相关知识"
        
        formatted = []
        for i, result in enumerate(results[:3], 1):  # 最多显示3条
            title = result.get("title", "未知标题")
            content = result.get("content", "")[:100]  # 截取前100字符
            formatted.append(f"{i}. {title}\n   {content}...")
        
        return "\n\n".join(formatted)
    
    def _format_case_results(self, cases: List[Dict[str, Any]]) -> str:
        """格式化案例结果"""
        if not cases:
            return "未找到相关案例"
        
        formatted = []
        for i, case in enumerate(cases[:2], 1):  # 最多显示2个案例
            title = case.get("title", "未知案例")
            description = case.get("description", "")[:80]
            formatted.append(f"{i}. {title}\n   {description}...")
        
        return "\n\n".join(formatted)