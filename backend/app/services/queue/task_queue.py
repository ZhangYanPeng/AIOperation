"""
任务队列消息定义和处理
"""

import json
import uuid
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from app.services.queue.kafka_client import kafka_client

class TaskType(str, Enum):
    """任务类型枚举"""
    DIAGNOSIS = "diagnosis"  # 诊断任务
    EXECUTION = "execution"  # 执行任务
    NOTIFICATION = "notification"  # 通知任务
    MONITORING = "monitoring"  # 监控任务
    ANALYSIS = "analysis"  # 分析任务


class TaskPriority(str, Enum):
    """任务优先级"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class TaskMessage(BaseModel):
    """任务消息模型"""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_type: TaskType
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    
    # 任务数据
    payload: Dict[str, Any] = Field(default_factory=dict)
    
    # 任务配置
    timeout: int = Field(default=300, description="任务超时时间(秒)")
    retry_count: int = Field(default=0, description="重试次数")
    max_retries: int = Field(default=3, description="最大重试次数")
    
    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # 执行信息
    executor: Optional[str] = None
    error_message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    
    # 追踪信息
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    correlation_id: Optional[str] = None
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return self.model_dump_json()
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TaskMessage':
        """从JSON字符串创建实例"""
        return cls.model_validate_json(json_str)
    
    def mark_started(self, executor: str):
        """标记任务开始"""
        self.status = TaskStatus.PROCESSING
        self.started_at = datetime.now()
        self.executor = executor
    
    def mark_completed(self, result: Dict[str, Any]):
        """标记任务完成"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now()
        self.result = result
    
    def mark_failed(self, error: str):
        """标记任务失败"""
        self.status = TaskStatus.FAILED
        self.completed_at = datetime.now()
        self.error_message = error
        self.retry_count += 1
    
    def should_retry(self) -> bool:
        """检查是否应该重试"""
        return self.retry_count < self.max_retries and self.status == TaskStatus.FAILED
    
    def is_expired(self) -> bool:
        """检查任务是否超时"""
        if not self.started_at:
            return False
        
        elapsed = (datetime.now() - self.started_at).total_seconds()
        return elapsed > self.timeout


class TaskQueue:
    """任务队列管理器"""
    
    # Kafka主题配置
    TOPICS = {
        TaskType.DIAGNOSIS: "diagnosis-tasks",
        TaskType.EXECUTION: "execution-tasks", 
        TaskType.NOTIFICATION: "notification-tasks",
        TaskType.MONITORING: "monitoring-tasks",
        TaskType.ANALYSIS: "analysis-tasks"
    }
    
    # 死信队列主题
    DLQ_TOPICS = {
        task_type: f"{topic}-dlq" 
        for task_type, topic in TOPICS.items()
    }
    
    def __init__(self):
        self.client = kafka_client
    
    async def enqueue(self, task: TaskMessage) -> bool:
        """将任务加入队列"""
        try:
            topic = self.TOPICS.get(task.task_type)
            if not topic:
                raise ValueError(f"Unknown task type: {task.task_type}")
            
            # 根据优先级选择分区策略
            partition = self._get_partition_by_priority(task.priority)
            
            # 发送任务消息
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id,
                partition=partition
            )
            
            if success:
                print(f"Task {task.task_id} enqueued to {topic}")
            
            return success
            
        except Exception as e:
            print(f"Failed to enqueue task {task.task_id}: {e}")
            return False
    
    async def enqueue_batch(self, tasks: List[TaskMessage]) -> int:
        """批量加入任务到队列"""
        success_count = 0
        
        for task in tasks:
            if await self.enqueue(task):
                success_count += 1
        
        print(f"Enqueued {success_count}/{len(tasks)} tasks")
        return success_count
    
    async def send_to_dlq(self, task: TaskMessage) -> bool:
        """发送任务到死信队列"""
        try:
            dlq_topic = self.DLQ_TOPICS.get(task.task_type)
            if not dlq_topic:
                raise ValueError(f"No DLQ configured for task type: {task.task_type}")
            
            # 添加DLQ标记
            task.payload["dlq_reason"] = task.error_message or "Max retries exceeded"
            task.payload["original_topic"] = self.TOPICS[task.task_type]
            
            success = await self.client.send_message(
                topic=dlq_topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                print(f"Task {task.task_id} sent to DLQ: {dlq_topic}")
            
            return success
            
        except Exception as e:
            print(f"Failed to send task {task.task_id} to DLQ: {e}")
            return False
    
    def _get_partition_by_priority(self, priority: TaskPriority) -> Optional[int]:
        """根据优先级选择分区"""
        # 高优先级任务使用特定分区以便优先处理
        priority_map = {
            TaskPriority.URGENT: 0,
            TaskPriority.HIGH: 1,
            TaskPriority.NORMAL: None,  # 使用默认分区策略
            TaskPriority.LOW: 2
        }
        return priority_map.get(priority)
    
    async def create_diagnosis_task(
        self,
        session_id: str,
        user_id: str,
        query: str,
        context: Dict[str, Any] = None,
        priority: TaskPriority = TaskPriority.NORMAL
    ) -> TaskMessage:
        """创建诊断任务"""
        task = TaskMessage(
            task_type=TaskType.DIAGNOSIS,
            priority=priority,
            session_id=session_id,
            user_id=user_id,
            payload={
                "query": query,
                "context": context or {},
                "session_id": session_id
            }
        )
        
        await self.enqueue(task)
        return task
    
    async def create_execution_task(
        self,
        command: str,
        environment: Dict[str, Any],
        session_id: str,
        user_id: str,
        priority: TaskPriority = TaskPriority.HIGH
    ) -> TaskMessage:
        """创建执行任务"""
        task = TaskMessage(
            task_type=TaskType.EXECUTION,
            priority=priority,
            session_id=session_id,
            user_id=user_id,
            payload={
                "command": command,
                "environment": environment,
                "session_id": session_id
            },
            timeout=600  # 执行任务超时时间更长
        )
        
        await self.enqueue(task)
        return task
    
    async def create_notification_task(
        self,
        recipient: str,
        message: str,
        notification_type: str = "info",
        priority: TaskPriority = TaskPriority.NORMAL
    ) -> TaskMessage:
        """创建通知任务"""
        task = TaskMessage(
            task_type=TaskType.NOTIFICATION,
            priority=priority,
            payload={
                "recipient": recipient,
                "message": message,
                "type": notification_type
            },
            timeout=60  # 通知任务超时时间较短
        )
        
        await self.enqueue(task)
        return task


# 全局任务队列实例
task_queue = TaskQueue()


async def get_task_queue() -> TaskQueue:
    """获取任务队列实例"""
    return task_queue