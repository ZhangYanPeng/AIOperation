"""
AgentScope智能体基类
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Callable, Awaitable
from dataclasses import dataclass, field
from enum import Enum
import uuid
import time
import asyncio
from app.services.llm.llm_service import get_llm_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentRole(str, Enum):
    """智能体角色枚举"""
    DIAGNOSIS = "diagnosis"      # 诊断智能体
    EXECUTION = "execution"      # 执行智能体
    KNOWLEDGE = "knowledge"      # 知识智能体
    ANALYSIS = "analysis"        # 分析智能体
    COORDINATOR = "coordinator"  # 协调智能体


class AgentStatus(str, Enum):
    """智能体状态枚举"""
    IDLE = "idle"               # 空闲等待
    PROCESSING = "processing"   # 正在处理
    WAITING = "waiting"         # 等待依赖
    ERROR = "error"             # 错误状态
    COMPLETE = "complete"       # 任务完成


class MessagePriority(str, Enum):
    """消息优先级枚举"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class AgentMessage:
    """智能体消息"""
    id: str
    sender: str
    receiver: str
    content: str
    message_type: str
    metadata: Dict[str, Any]
    timestamp: float
    priority: MessagePriority = MessagePriority.NORMAL
    requires_response: bool = False
    correlation_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "id": self.id,
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "message_type": self.message_type,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "priority": self.priority,
            "requires_response": self.requires_response,
            "correlation_id": self.correlation_id,
            "context": self.context
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentMessage':
        """从字典创建消息"""
        return cls(
            id=data["id"],
            sender=data["sender"],
            receiver=data["receiver"],
            content=data["content"],
            message_type=data["message_type"],
            metadata=data["metadata"],
            timestamp=data["timestamp"],
            priority=MessagePriority(data.get("priority", MessagePriority.NORMAL)),
            requires_response=data.get("requires_response", False),
            correlation_id=data.get("correlation_id"),
            context=data.get("context", {})
        )


@dataclass
class AgentTask:
    """智能体任务"""
    id: str
    name: str
    description: str
    input_data: Dict[str, Any]
    status: str  # pending, running, completed, failed
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    priority: MessagePriority = MessagePriority.NORMAL
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    timeout_seconds: Optional[int] = None
    retry_count: int = 0
    max_retries: int = 3
    dependencies: List[str] = field(default_factory=list)
    parent_task_id: Optional[str] = None
    
    def duration(self) -> Optional[float]:
        """计算任务执行时长"""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    def is_expired(self) -> bool:
        """检查任务是否超时"""
        if not self.timeout_seconds or not self.started_at:
            return False
        return (time.time() - self.started_at) > self.timeout_seconds


class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(
        self, 
        agent_id: str, 
        role: AgentRole, 
        name: str,
        description: str = "",
        max_concurrent_tasks: int = 5
    ):
        self.agent_id = agent_id
        self.role = role
        self.name = name
        self.description = description
        self.max_concurrent_tasks = max_concurrent_tasks  # 最大并发任务数
        self.status = AgentStatus.IDLE  # 添加状态属性
        
        # 安全初始化 LLM 服务
        try:
            self.llm_service = get_llm_service()
            logger.info(f"LLM service initialized for agent {agent_id}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM service for agent {agent_id}", error=str(e))
            self.llm_service = None
            
        self.message_history: List[AgentMessage] = []
        self.tasks: Dict[str, AgentTask] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.active_tasks: Dict[str, asyncio.Task] = {}
        
        # 协作机制
        self.collaborators: Dict[str, 'BaseAgent'] = {}
        self.message_handlers: Dict[str, Callable[[AgentMessage], Awaitable[AgentMessage]]] = {}
        self.task_processors: Dict[str, Callable[[AgentTask], Awaitable[Dict[str, Any]]]] = {}
        
        # 性能监控
        self.metrics = {
            "messages_processed": 0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "average_response_time": 0.0,
            "last_activity": time.time()
        }
        
        # 启动消息处理循环
        self._running = True
        self._message_processor_task = None
    
    @abstractmethod
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        pass
    
    @abstractmethod
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        pass
    
    async def send_message(
        self, 
        receiver: str, 
        content: str, 
        message_type: str = "text",
        metadata: Optional[Dict[str, Any]] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        requires_response: bool = False,
        correlation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentMessage:
        """发送消息"""
        message = AgentMessage(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=receiver,
            content=content,
            message_type=message_type,
            metadata=metadata or {},
            timestamp=time.time(),
            priority=priority,
            requires_response=requires_response,
            correlation_id=correlation_id,
            context=context or {}
        )
        
        self.message_history.append(message)
        self.metrics["messages_processed"] += 1
        self.metrics["last_activity"] = time.time()
        
        logger.info(
            "Agent sent message",
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type,
            priority=priority
        )
        
        # 如果有协作者，直接发送给对方
        if receiver in self.collaborators:
            await self.collaborators[receiver].receive_message(message)
        
        return message
    
    async def receive_message(self, message: AgentMessage) -> None:
        """接收消息"""
        self.message_history.append(message)
        self.metrics["last_activity"] = time.time()
        
        # 根据优先级插入消息队列
        await self.message_queue.put(message)
        
        logger.info(
            "Agent received message",
            receiver=self.agent_id,
            sender=message.sender,
            message_type=message.message_type,
            priority=message.priority
        )
    
    def create_task(
        self, 
        name: str, 
        description: str, 
        input_data: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL,
        timeout_seconds: Optional[int] = None,
        dependencies: Optional[List[str]] = None,
        parent_task_id: Optional[str] = None
    ) -> AgentTask:
        """创建任务"""
        task = AgentTask(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            input_data=input_data,
            status="pending",
            priority=priority,
            timeout_seconds=timeout_seconds,
            dependencies=dependencies or [],
            parent_task_id=parent_task_id
        )
        
        self.tasks[task.id] = task
        return task
    
    async def run_task(self, task_id: str) -> Dict[str, Any]:
        """运行任务"""
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found")
        
        task = self.tasks[task_id]
        
        # 检查依赖是否完成
        if not await self._check_dependencies(task):
            raise ValueError(f"Task dependencies not satisfied: {task.dependencies}")
        
        # 检查并发任务限制
        if len(self.active_tasks) >= self.max_concurrent_tasks:
            raise ValueError(f"Maximum concurrent tasks ({self.max_concurrent_tasks}) reached")
        
        task.status = "running"
        task.started_at = time.time()
        self.status = AgentStatus.PROCESSING
        
        # 记录任务执行开始
        logger.info(
            "🛠️ [智能体] 开始执行任务",
            agent_id=self.agent_id,
            agent_name=self.name,
            task_id=task_id,
            task_name=task.name,
            task_description=task.description
        )
        
        try:
            # 创建任务执行协程
            async_task = asyncio.create_task(self._execute_with_timeout(task))
            self.active_tasks[task_id] = async_task
            
            result = await async_task
            task.result = result
            task.status = "completed"
            task.completed_at = time.time()
            self.metrics["tasks_completed"] += 1
            
            # 更新平均响应时间
            duration = task.duration()
            if duration:
                self._update_average_response_time(duration)
            
            logger.info(
                "✅ [智能体] 任务执行完成",
                agent_id=self.agent_id,
                agent_name=self.name,
                task_id=task_id,
                task_name=task.name,
                duration=duration
            )
            
            return result
            
        except asyncio.TimeoutError:
            task.error = "Task timeout"
            task.status = "failed"
            task.completed_at = time.time()
            self.metrics["tasks_failed"] += 1
            
            logger.error(
                "Agent task timeout",
                agent_id=self.agent_id,
                task_id=task_id,
                task_name=task.name,
                timeout_seconds=task.timeout_seconds
            )
            
            raise
            
        except Exception as e:
            task.error = str(e)
            task.status = "failed"
            task.completed_at = time.time()
            self.metrics["tasks_failed"] += 1
            
            # 重试机制
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = "pending"
                task.started_at = None
                task.completed_at = None
                
                logger.warning(
                    "Agent task failed, retrying",
                    agent_id=self.agent_id,
                    task_id=task_id,
                    task_name=task.name,
                    retry_count=task.retry_count,
                    error=str(e)
                )
                
                # 延迟重试
                await asyncio.sleep(2 ** task.retry_count)
                return await self.run_task(task_id)
            
            logger.error(
                "Agent task failed permanently",
                agent_id=self.agent_id,
                task_id=task_id,
                task_name=task.name,
                error=str(e)
            )
            
            raise
            
        finally:
            # 清理活跃任务
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
            
            # 更新状态
            if not self.active_tasks:
                self.status = AgentStatus.IDLE
    
    def get_task_status(self, task_id: str) -> Optional[str]:
        """获取任务状态"""
        task = self.tasks.get(task_id)
        return task.status if task else None
    
    def get_message_history(
        self, 
        limit: Optional[int] = None
    ) -> List[AgentMessage]:
        """获取消息历史"""
        if limit:
            return self.message_history[-limit:]
        return self.message_history.copy()
    
    def clear_history(self) -> None:
        """清除历史记录"""
        self.message_history.clear()
        self.tasks.clear()
        
        # 取消所有活跃任务
        for task in self.active_tasks.values():
            task.cancel()
        self.active_tasks.clear()
        
        # 重置指标
        self.metrics = {
            "messages_processed": 0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "average_response_time": 0.0,
            "last_activity": time.time()
        }


    # 新增协作方法
    
    def add_collaborator(self, agent: 'BaseAgent') -> None:
        """添加协作智能体"""
        self.collaborators[agent.agent_id] = agent
        logger.info(
            "Added collaborator",
            agent_id=self.agent_id,
            collaborator_id=agent.agent_id
        )
    
    def remove_collaborator(self, agent_id: str) -> None:
        """移除协作智能体"""
        if agent_id in self.collaborators:
            del self.collaborators[agent_id]
            logger.info(
                "Removed collaborator",
                agent_id=self.agent_id,
                collaborator_id=agent_id
            )
    
    def register_message_handler(
        self, 
        message_type: str, 
        handler: Callable[[AgentMessage], Awaitable[AgentMessage]]
    ) -> None:
        """注册消息处理器"""
        self.message_handlers[message_type] = handler
        logger.info(
            "Registered message handler",
            agent_id=self.agent_id,
            message_type=message_type
        )
    
    def register_task_processor(
        self, 
        task_type: str, 
        processor: Callable[[AgentTask], Awaitable[Dict[str, Any]]]
    ) -> None:
        """注册任务处理器"""
        self.task_processors[task_type] = processor
        logger.info(
            "Registered task processor",
            agent_id=self.agent_id,
            task_type=task_type
        )
    
    async def broadcast_message(
        self, 
        content: str, 
        message_type: str = "broadcast",
        metadata: Optional[Dict[str, Any]] = None,
        exclude_agents: Optional[List[str]] = None
    ) -> List[AgentMessage]:
        """广播消息给所有协作者"""
        exclude_agents = exclude_agents or []
        messages = []
        
        for agent_id, agent in self.collaborators.items():
            if agent_id not in exclude_agents:
                message = await self.send_message(
                    receiver=agent_id,
                    content=content,
                    message_type=message_type,
                    metadata=metadata
                )
                messages.append(message)
        
        return messages
    
    async def request_collaboration(
        self, 
        target_agent_id: str, 
        task_description: str,
        input_data: Dict[str, Any],
        timeout_seconds: Optional[int] = 30
    ) -> Dict[str, Any]:
        """请求其他智能体协作"""
        if target_agent_id not in self.collaborators:
            raise ValueError(f"Agent {target_agent_id} is not a collaborator")
        
        # 创建协作请求消息
        correlation_id = str(uuid.uuid4())
        await self.send_message(
            receiver=target_agent_id,
            content=task_description,
            message_type="collaboration_request",
            metadata={
                "task_data": input_data,
                "requester": self.agent_id
            },
            requires_response=True,
            correlation_id=correlation_id
        )
        
        # 等待响应
        start_time = time.time()
        while True:
            if timeout_seconds and (time.time() - start_time) > timeout_seconds:
                raise asyncio.TimeoutError(f"Collaboration request timeout: {target_agent_id}")
            
            # 检查消息历史中是否有响应
            for message in reversed(self.message_history):
                if (message.correlation_id == correlation_id and 
                    message.sender == target_agent_id and
                    message.message_type == "collaboration_response"):
                    return message.metadata.get("result", {})
            
            await asyncio.sleep(0.1)
    
    async def start_message_processor(self) -> None:
        """启动消息处理循环"""
        if self._message_processor_task is None:
            self._message_processor_task = asyncio.create_task(self._process_messages())
    
    async def stop_message_processor(self) -> None:
        """停止消息处理循环"""
        self._running = False
        if self._message_processor_task:
            self._message_processor_task.cancel()
            try:
                await self._message_processor_task
            except asyncio.CancelledError:
                pass
            self._message_processor_task = None
    
    async def _process_messages(self) -> None:
        """消息处理循环"""
        while self._running:
            try:
                # 等待消息
                message = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                
                # 处理消息
                await self._handle_message(message)
                
            except asyncio.TimeoutError:
                # 超时继续循环
                continue
            except Exception as e:
                logger.error(
                    "Message processing error",
                    agent_id=self.agent_id,
                    error=str(e)
                )
    
    async def _handle_message(self, message: AgentMessage) -> None:
        """处理单个消息"""
        try:
            # 记录消息处理开始
            logger.info(
                "📬 [智能体] 开始处理消息",
                agent_id=self.agent_id,
                agent_name=self.name,
                message_type=message.message_type,
                sender=message.sender,
                message_id=message.id
            )
            
            # 检查是否有专用处理器
            if message.message_type in self.message_handlers:
                response = await self.message_handlers[message.message_type](message)
            else:
                # 使用默认处理
                response = await self.process_message(message)
            
            # 记录消息处理完成
            logger.info(
                "✅ [智能体] 消息处理完成",
                agent_id=self.agent_id,
                agent_name=self.name,
                message_type=message.message_type,
                message_id=message.id
            )
            
            # 如果需要响应，发送响应
            if message.requires_response and response:
                await self.send_message(
                    receiver=message.sender,
                    content=response.content,
                    message_type="response",
                    metadata=response.metadata,
                    correlation_id=message.correlation_id
                )
                
        except Exception as e:
            logger.error(
                "❌ [智能体] 消息处理错误",
                agent_id=self.agent_id,
                agent_name=self.name,
                message_id=message.id,
                message_type=message.message_type,
                error=str(e)
            )
    
    async def _execute_with_timeout(self, task: AgentTask) -> Dict[str, Any]:
        """带超时的任务执行"""
        if task.timeout_seconds:
            return await asyncio.wait_for(
                self.execute_task(task), 
                timeout=task.timeout_seconds
            )
        else:
            return await self.execute_task(task)
    
    async def _check_dependencies(self, task: AgentTask) -> bool:
        """检查任务依赖是否满足"""
        for dep_id in task.dependencies:
            dep_task = self.tasks.get(dep_id)
            if not dep_task or dep_task.status != "completed":
                return False
        return True
    
    def _update_average_response_time(self, duration: float) -> None:
        """更新平均响应时间"""
        current_avg = self.metrics["average_response_time"]
        total_tasks = self.metrics["tasks_completed"]
        
        if total_tasks == 1:
            self.metrics["average_response_time"] = duration
        else:
            # 使用指数移动平均
            alpha = 0.1
            self.metrics["average_response_time"] = (alpha * duration + 
                                                    (1 - alpha) * current_avg)
    
    def get_status_info(self) -> Dict[str, Any]:
        """获取智能体状态信息"""
        return {
            "agent_id": self.agent_id,
            "role": self.role,
            "name": self.name,
            "status": self.status,
            "metrics": self.metrics.copy(),
            "active_tasks": len(self.active_tasks),
            "pending_tasks": len([t for t in self.tasks.values() if t.status == "pending"]),
            "collaborators": list(self.collaborators.keys()),
            "message_handlers": list(self.message_handlers.keys()),
            "task_processors": list(self.task_processors.keys())
        }