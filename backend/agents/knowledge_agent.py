"""
知识智能体
负责知识检索、匹配和推荐
"""
import os
from typing import Dict, List, Any, Optional, Union
import json
import re
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.core.logging import get_logger

# 检查是否禁用向量服务
DISABLE_VECTOR_SERVICE = os.getenv("DISABLE_VECTOR_SERVICE", "false").lower() == "true"

if not DISABLE_VECTOR_SERVICE:
    try:
        from app.services.vector.vector_service import get_vector_service
    except ImportError:
        DISABLE_VECTOR_SERVICE = True
        get_vector_service = None
else:
    get_vector_service = None

logger = get_logger(__name__)


class KnowledgeAgent(BaseAgent):
    """知识智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="knowledge_agent",
            role=AgentRole.KNOWLEDGE,
            name="知识专家",
            description="专业的知识检索和推荐专家"
        )
        self.vector_service = None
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
        input_data = task.input_data
        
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
        """处理知识查询"""
        query = message.content
        metadata = message.metadata
        context = metadata.get("context", {})
        
        logger.info(
            "📚 [知识智能体] 处理知识查询",
            query=query[:100] if len(query) > 100 else query,
            session_id=context.get("session_id")
        )
        
        # 获取向量服务
        if not self.vector_service:
            try:
                if get_vector_service:
                    self.vector_service = await get_vector_service()
                    logger.info("Vector service initialized successfully")
                else:
                    raise Exception("Vector service is disabled")
            except Exception as e:
                logger.error("Failed to initialize vector service", error=str(e))
                return await self.send_message(
                    receiver=message.sender,
                    content="知识库服务暂不可用",
                    message_type="knowledge_response",
                    metadata={"error": str(e)}
                )
        
        try:
            # 语义检索
            if self.vector_service:
                search_results = await self.vector_service.search(
                    query=query,
                    top_k=10,
                    threshold=0.7,
                    filters={"category": "troubleshooting"}
                )
            else:
                search_results = []
            
            # 上下文关联检索
            contextual_results = await self._contextual_search(query, context)
            
            # 统一转换为字典格式
            normalized_results = self._normalize_search_results(search_results + contextual_results)
            
            # 相关性评分和排序
            ranked_results = await self._rank_knowledge_results(
                normalized_results,
                query,
                context
            )
            
            response_content = self._format_knowledge_results(ranked_results)
            response_metadata = {
                "search_results": ranked_results,
                "total_results": len(ranked_results),
                "search_query": query,
                "retrieval_method": "semantic_search"
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="knowledge_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Knowledge query failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"知识检索失败: {str(e)}",
                message_type="knowledge_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_interface_lookup(self, message: AgentMessage) -> AgentMessage:
        """处理接口文档查找"""
        interface_name = message.content
        
        try:
            # 查找接口文档
            if self.vector_service:
                interface_docs = await self.vector_service.search(
                    query=interface_name,
                    top_k=5,
                    filters={"category": "interfaces"}
                )
            else:
                interface_docs = []
            
            if interface_docs:
                # 统一转换为字典格式
                normalized_docs = self._normalize_search_results(interface_docs)
                
                # 解析接口文档
                parsed_docs = await self._parse_interface_docs(normalized_docs[0])
                
                response_content = f"找到接口文档：{interface_name}"
                response_metadata = {
                    "interface_spec": parsed_docs,
                    "available": True,
                    "source_document": normalized_docs[0].get("metadata", {})
                }
            else:
                response_content = f"未找到接口文档：{interface_name}"
                response_metadata = {
                    "interface_spec": None,
                    "available": False
                }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="interface_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Interface lookup failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"接口查找失败: {str(e)}",
                message_type="interface_response",
                metadata={"error": str(e), "available": False}
            )
    
    async def _handle_case_search(self, message: AgentMessage) -> AgentMessage:
        """处理案例搜索"""
        query = message.content
        metadata = message.metadata
        context = metadata.get("context", {})
        
        try:
            # 搜索相似案例
            if self.vector_service:
                case_results = await self.vector_service.search(
                    query=query,
                    top_k=5,
                    filters={"category": "case_studies"}
                )
            else:
                case_results = []
            
            # 统一转换为字典格式
            normalized_cases = self._normalize_search_results(case_results)
            
            # 根据问题类型和上下文筛选案例
            filtered_cases = await self._filter_cases_by_context(normalized_cases, context)
            
            response_content = self._format_case_results(filtered_cases)
            response_metadata = {
                "cases": filtered_cases,
                "total_cases": len(filtered_cases),
                "search_query": query
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="case_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Case search failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"案例搜索失败: {str(e)}",
                message_type="case_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_knowledge_feedback(self, message: AgentMessage) -> AgentMessage:
        """处理知识反馈"""
        feedback_data = message.metadata.get("feedback", {})
        knowledge_id = feedback_data.get("knowledge_id")
        rating = feedback_data.get("rating", 0)
        comments = feedback_data.get("comments", "")
        
        try:
            # 记录反馈
            await self._record_knowledge_feedback(knowledge_id, rating, comments)
            
            # 如果评分较低，标记为需要优化
            if rating < 3:
                await self._mark_for_optimization(knowledge_id, comments)
            
            response_content = "反馈已记录，谢谢！"
            response_metadata = {
                "feedback_recorded": True,
                "knowledge_id": knowledge_id
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="feedback_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Knowledge feedback handling failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"反馈记录失败: {str(e)}",
                message_type="feedback_response",
                metadata={"error": str(e), "feedback_recorded": False}
            )
    
    def _normalize_search_results(self, results: List[Union[Dict, Any]]) -> List[Dict]:
        """统一搜索结果格式为字典列表"""
        normalized = []
        
        for result in results:
            # 如果已经是字典，直接使用
            if isinstance(result, dict):
                normalized.append(result)
            # 如果是 Pydantic 模型
            elif hasattr(result, 'model_dump'):
                normalized.append(result.model_dump())
            elif hasattr(result, 'dict'):
                normalized.append(result.dict())
            # 如果是其他对象，尝试转换
            elif hasattr(result, '__dict__'):
                normalized.append({
                    "score": getattr(result, 'score', 0.0),
                    "content": getattr(result, 'content', ''),
                    "metadata": getattr(result, 'metadata', {}),
                    "id": getattr(result, 'id', getattr(result, 'document_id', '')),
                    "filename": getattr(result, 'filename', ''),
                    "chunk_id": getattr(result, 'chunk_id', '')
                })
            else:
                logger.warning(f"无法转换搜索结果类型: {type(result)}")
        
        return normalized
    
    async def _contextual_search(self, query: str, context: Dict[str, Any]) -> List[Dict]:
        """上下文关联检索"""
        # 提取上下文关键信息
        problem_category = context.get("problem_category", "")
        system_type = context.get("system_type", "")
        previous_steps = context.get("previous_steps", [])
        
        # 构建上下文增强查询
        enhanced_query = f"{query} {problem_category} {system_type}"
        if previous_steps:
            step_keywords = " ".join([step.get("description", "") for step in previous_steps])
            enhanced_query += f" {step_keywords}"
        
        try:
            # 执行上下文检索
            if self.vector_service:
                contextual_results = await self.vector_service.search(
                    query=enhanced_query,
                    top_k=5,
                    threshold=0.6
                )
                
                # 统一转换为字典格式
                return self._normalize_search_results(contextual_results)
            else:
                return []
        except Exception as e:
            logger.warning("Contextual search failed", error=str(e))
            return []
    
    async def _rank_knowledge_results(
        self, 
        results: List[Dict], 
        query: str, 
        context: Dict[str, Any]
    ) -> List[Dict]:
        """知识结果相关性评分和排序"""
        ranked_results = []
        
        for result in results:
            # 确保 result 是字典类型
            if not isinstance(result, dict):
                logger.warning(f"跳过非字典类型的结果: {type(result)}")
                continue
            
            score = result.get("score", 0.0)
            content = result.get("content", "")
            metadata = result.get("metadata", {})
            
            # 上下文相关性加分
            problem_category = context.get("problem_category", "")
            if problem_category and problem_category in content:
                score += 0.1
            
            # 成功案例加分
            if "成功" in metadata.get("status", ""):
                score += 0.15
            
            # 最近更新的知识加分
            created_time = metadata.get("created_time")
            if created_time:
                # 简单的时间衰减 - 实际实现中可以更复杂
                import datetime
                try:
                    created_dt = datetime.datetime.fromisoformat(created_time.replace('Z', '+00:00'))
                    age_days = (datetime.datetime.now(datetime.timezone.utc) - created_dt).days
                    if age_days < 30:
                        score += 0.05
                except:
                    pass
            
            # 知识类型相关性
            knowledge_type = metadata.get("type", "")
            if knowledge_type == "interface" and "接口" in query:
                score += 0.1
            elif knowledge_type == "troubleshooting" and any(word in query for word in ["故障", "问题", "错误"]):
                score += 0.1
            
            result["final_score"] = score
            ranked_results.append(result)
        
        # 按得分排序，去重
        seen_content = set()
        unique_results = []
        
        for result in sorted(ranked_results, key=lambda x: x["final_score"], reverse=True):
            content_hash = hash(result.get("content", "")[:200])
            if content_hash not in seen_content:
                seen_content.add(content_hash)
                unique_results.append(result)
        
        return unique_results[:10]  # 返回前10个结果
    
    def _format_knowledge_results(self, results: List[Dict]) -> str:
        """格式化知识结果"""
        if not results:
            return "未找到相关知识"
        
        formatted = "找到以下相关知识：\n\n"
        
        for i, result in enumerate(results[:5], 1):
            metadata = result.get("metadata", {})
            title = metadata.get("title", f"知识条目{i}")
            score = result.get("final_score", 0.0)
            content_preview = result.get("content", "")[:200] + "..."
            
            formatted += f"{i}. {title} (相关度: {score:.2f})\n"
            formatted += f"   {content_preview}\n\n"
        
        if len(results) > 5:
            formatted += f"另外还有 {len(results) - 5} 个相关结果可供参考。"
        
        return formatted
    
    def _format_case_results(self, cases: List[Dict]) -> str:
        """格式化案例结果"""
        if not cases:
            return "未找到相关案例"
        
        formatted = "找到以下相关案例：\n\n"
        
        for i, case in enumerate(cases, 1):
            metadata = case.get("metadata", {})
            title = metadata.get("title", f"案例{i}")
            success_rate = metadata.get("success_rate", "未知")
            summary = case.get("content", "")[:150] + "..."
            
            formatted += f"{i}. {title} (成功率: {success_rate})\n"
            formatted += f"   {summary}\n\n"
        
        return formatted
    
    async def _parse_interface_docs(self, doc: Dict) -> Dict[str, Any]:
        """解析接口文档"""
        content = doc.get("content", "")
        
        # 简单的markdown解析器
        interface_spec = {
            "name": "",
            "service": "",
            "path": "",
            "method": "",
            "auth_type": "",
            "description": "",
            "parameters": {
                "path": [],
                "query": [],
                "body": []
            },
            "responses": {
                "success": {},
                "error": {}
            },
            "examples": []
        }
        
        lines = content.split('\n')
        current_section = ""
        current_param_type = ""
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('# '):
                interface_spec["name"] = line[2:]
            elif "服务名称" in line and ":" in line:
                interface_spec["service"] = line.split(":")[-1].strip()
            elif "接口路径" in line and ":" in line:
                interface_spec["path"] = line.split(":")[-1].strip()
            elif "请求方法" in line and ":" in line:
                interface_spec["method"] = line.split(":")[-1].strip()
            elif "认证方式" in line and ":" in line:
                interface_spec["auth_type"] = line.split(":")[-1].strip()
            elif line.startswith("## 功能描述"):
                current_section = "description"
            elif line.startswith("### 路径参数"):
                current_section = "parameters"
                current_param_type = "path"
            elif line.startswith("### 查询参数"):
                current_section = "parameters"
                current_param_type = "query"
            elif line.startswith("### 请求体参数"):
                current_section = "parameters"
                current_param_type = "body"
            elif line.startswith("### 成功响应"):
                current_section = "success_response"
            elif line.startswith("### 错误响应"):
                current_section = "error_response"
            elif current_section == "description" and line:
                interface_spec["description"] += line + " "
            elif (current_section == "parameters" and 
                  line.startswith('|') and 
                  current_param_type):
                # 解析参数表格
                parts = [p.strip() for p in line.split('|') if p.strip()]
                if len(parts) >= 4 and parts[0] != "参数名":  # 跳过表头
                    interface_spec["parameters"][current_param_type].append({
                        "name": parts[0],
                        "type": parts[1],
                        "required": parts[2] == "是",
                        "description": parts[3],
                        "example": parts[4] if len(parts) > 4 else ""
                    })
            elif current_section in ["success_response", "error_response"] and line.startswith("```json"):
                # 开始解析JSON示例
                continue
        
        return interface_spec
    
    async def _filter_cases_by_context(
        self, 
        cases: List[Dict], 
        context: Dict[str, Any]
    ) -> List[Dict]:
        """根据上下文筛选案例"""
        filtered = []
        
        problem_category = context.get("problem_category", "")
        system_type = context.get("system_type", "")
        
        for case in cases:
            metadata = case.get("metadata", {})
            case_category = metadata.get("category", "")
            case_system = metadata.get("system_type", "")
            
            # 计算相关性得分
            relevance_score = 0
            
            if problem_category and case_category:
                if problem_category == case_category:
                    relevance_score += 0.5
                elif problem_category in case_category or case_category in problem_category:
                    relevance_score += 0.3
            
            if system_type and case_system:
                if system_type == case_system:
                    relevance_score += 0.3
                elif system_type in case_system or case_system in system_type:
                    relevance_score += 0.2
            
            # 成功率加分
            success_rate = metadata.get("success_rate", 0)
            if isinstance(success_rate, (int, float)) and success_rate > 80:
                relevance_score += 0.2
            
            if relevance_score > 0.3:  # 设定最低相关性阈值
                case["relevance_score"] = relevance_score
                filtered.append(case)
        
        # 按相关性排序
        filtered.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        return filtered
    
    async def _record_knowledge_feedback(
        self, 
        knowledge_id: str, 
        rating: int, 
        comments: str
    ) -> None:
        """记录知识反馈"""
        feedback_record = {
            "knowledge_id": knowledge_id,
            "rating": rating,
            "comments": comments,
            "timestamp": time.time(),
            "agent_id": self.agent_id
        }
        
        # 这里应该存储到数据库中
        # 目前先记录到日志
        logger.info(
            "Knowledge feedback recorded",
            **feedback_record
        )
    
    async def _mark_for_optimization(self, knowledge_id: str, reason: str) -> None:
        """标记知识需要优化"""
        optimization_record = {
            "knowledge_id": knowledge_id,
            "reason": reason,
            "timestamp": time.time(),
            "status": "pending"
        }
        
        logger.warning(
            "Knowledge marked for optimization",
            **optimization_record
        )
    
    # 任务处理器实现
    
    async def _search_knowledge_task(self, task: AgentTask) -> Dict[str, Any]:
        """搜索知识任务"""
        input_data = task.input_data
        query = input_data.get("query", "")
        category = input_data.get("category", "")
        top_k = input_data.get("top_k", 10)
        
        if not self.vector_service and get_vector_service:
            self.vector_service = await get_vector_service()
        
        filters = {}
        if category:
            filters["category"] = category
        
        if self.vector_service:
            results = await self.vector_service.search(
                query=query,
                top_k=top_k,
                filters=filters
            )
            
            # 统一转换为字典格式
            normalized_results = self._normalize_search_results(results)
        else:
            normalized_results = []
        
        return {
            "results": normalized_results,
            "total_count": len(normalized_results),
            "query": query,
            "category": category
        }
    
    async def _get_interface_docs_task(self, task: AgentTask) -> Dict[str, Any]:
        """获取接口文档任务"""
        input_data = task.input_data
        interface_name = input_data.get("interface_name", "")
        
        if not self.vector_service and get_vector_service:
            self.vector_service = await get_vector_service()
        
        if self.vector_service:
            results = await self.vector_service.search(
                query=interface_name,
                top_k=5,
                filters={"category": "interfaces"}
            )
            
            if results:
                # 统一转换为字典格式
                normalized_results = self._normalize_search_results(results)
                interface_spec = await self._parse_interface_docs(normalized_results[0])
                return {
                    "interface_spec": interface_spec,
                    "available": True,
                    "source_document": normalized_results[0]
                }
        
        return {
            "interface_spec": None,
            "available": False,
            "message": f"Interface {interface_name} not found"
        }
    
    async def _recommend_cases_task(self, task: AgentTask) -> Dict[str, Any]:
        """推荐案例任务"""
        input_data = task.input_data
        problem_description = input_data.get("problem_description", "")
        context = input_data.get("context", {})
        
        if not self.vector_service and get_vector_service:
            self.vector_service = await get_vector_service()
        
        if self.vector_service:
            # 搜索相似案例
            case_results = await self.vector_service.search(
                query=problem_description,
                top_k=10,
                filters={"category": "case_studies"}
            )
            
            # 统一转换为字典格式
            normalized_cases = self._normalize_search_results(case_results)
            
            # 根据上下文筛选
            filtered_cases = await self._filter_cases_by_context(normalized_cases, context)
        else:
            normalized_cases = []
            filtered_cases = []
        
        return {
            "recommended_cases": filtered_cases[:5],
            "total_cases_found": len(normalized_cases),
            "filtered_count": len(filtered_cases)
        }
    
    async def _evaluate_knowledge_task(self, task: AgentTask) -> Dict[str, Any]:
        """评估知识质量任务"""
        input_data = task.input_data
        knowledge_id = input_data.get("knowledge_id", "")
        
        # 这里实现知识质量评估逻辑
        # 包括准确性、完整性、时效性等维度的评估
        
        evaluation_result = {
            "knowledge_id": knowledge_id,
            "accuracy_score": 0.85,
            "completeness_score": 0.78,
            "timeliness_score": 0.92,
            "overall_score": 0.85,
            "recommendations": [
                "增加更多使用示例",
                "更新部分过时的信息"
            ]
        }
        
        return evaluation_result


import time