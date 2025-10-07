"""
AgentScope智能体基类
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
import uuid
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


class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(
        self, 
        agent_id: str, 
        role: AgentRole, 
        name: str,
        description: str = ""
    ):
        self.agent_id = agent_id
        self.role = role
        self.name = name
        self.description = description
        
        # 安全初始化 LLM 服务
        try:
            self.llm_service = get_llm_service()
            logger.info(f"LLM service initialized for agent {agent_id}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM service for agent {agent_id}", error=str(e))
            self.llm_service = None
            
        self.message_history: List[AgentMessage] = []
        self.tasks: Dict[str, AgentTask] = {}
    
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
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentMessage:
        """发送消息"""
        message = AgentMessage(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=receiver,
            content=content,
            message_type=message_type,
            metadata=metadata or {},
            timestamp=time.time()
        )
        
        self.message_history.append(message)
        logger.info(
            "Agent sent message",
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type
        )
        
        return message
    
    async def receive_message(self, message: AgentMessage) -> None:
        """接收消息"""
        self.message_history.append(message)
        logger.info(
            "Agent received message",
            receiver=self.agent_id,
            sender=message.sender,
            message_type=message.message_type
        )
    
    def create_task(
        self, 
        name: str, 
        description: str, 
        input_data: Dict[str, Any]
    ) -> AgentTask:
        """创建任务"""
        task = AgentTask(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            input_data=input_data,
            status="pending"
        )
        
        self.tasks[task.id] = task
        return task
    
    async def run_task(self, task_id: str) -> Dict[str, Any]:
        """运行任务"""
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found")
        
        task = self.tasks[task_id]
        task.status = "running"
        
        try:
            result = await self.execute_task(task)
            task.result = result
            task.status = "completed"
            
            logger.info(
                "Agent task completed",
                agent_id=self.agent_id,
                task_id=task_id,
                task_name=task.name
            )
            
            return result
        except Exception as e:
            task.error = str(e)
            task.status = "failed"
            
            logger.error(
                "Agent task failed",
                agent_id=self.agent_id,
                task_id=task_id,
                task_name=task.name,
                error=str(e)
            )
            
            raise
    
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


import time
import uuid