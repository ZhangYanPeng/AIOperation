"""
任务生产者 - 负责发送任务到队列
"""

import logging
from typing import Dict, Any, Optional, List
from app.services.queue.kafka_client import kafka_client
from app.services.queue.task_queue import TaskMessage, TaskType, TaskPriority

logger = logging.getLogger(__name__)


class TaskProducer:
    """任务生产者"""
    
    def __init__(self):
        self.client = kafka_client
        
    async def send_diagnosis_task(
        self,
        session_id: str,
        user_id: str,
        query: str,
        context: Dict[str, Any] = None,
        priority: TaskPriority = TaskPriority.NORMAL,
        correlation_id: Optional[str] = None
    ) -> Optional[TaskMessage]:
        """发送诊断任务"""
        try:
            task = TaskMessage(
                task_type=TaskType.DIAGNOSIS,
                priority=priority,
                session_id=session_id,
                user_id=user_id,
                correlation_id=correlation_id,
                payload={
                    "query": query,
                    "context": context or {},
                    "session_id": session_id,
                    "user_id": user_id
                }
            )
            
            topic = "diagnosis-tasks"
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                logger.info(f"Diagnosis task {task.task_id} sent successfully")
                return task
            else:
                logger.error(f"Failed to send diagnosis task {task.task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending diagnosis task: {e}")
            return None
    
    async def send_execution_task(
        self,
        command: str,
        environment: Dict[str, Any],
        session_id: str,
        user_id: str,
        priority: TaskPriority = TaskPriority.HIGH,
        timeout: int = 600,
        correlation_id: Optional[str] = None
    ) -> Optional[TaskMessage]:
        """发送执行任务"""
        try:
            task = TaskMessage(
                task_type=TaskType.EXECUTION,
                priority=priority,
                session_id=session_id,
                user_id=user_id,
                correlation_id=correlation_id,
                timeout=timeout,
                payload={
                    "command": command,
                    "environment": environment,
                    "session_id": session_id,
                    "user_id": user_id
                }
            )
            
            topic = "execution-tasks"
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                logger.info(f"Execution task {task.task_id} sent successfully")
                return task
            else:
                logger.error(f"Failed to send execution task {task.task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending execution task: {e}")
            return None
    
    async def send_notification_task(
        self,
        recipient: str,
        message: str,
        notification_type: str = "info",
        channel: str = "websocket",
        priority: TaskPriority = TaskPriority.NORMAL,
        correlation_id: Optional[str] = None
    ) -> Optional[TaskMessage]:
        """发送通知任务"""
        try:
            task = TaskMessage(
                task_type=TaskType.NOTIFICATION,
                priority=priority,
                correlation_id=correlation_id,
                timeout=60,
                payload={
                    "recipient": recipient,
                    "message": message,
                    "type": notification_type,
                    "channel": channel
                }
            )
            
            topic = "notification-tasks"
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                logger.info(f"Notification task {task.task_id} sent successfully")
                return task
            else:
                logger.error(f"Failed to send notification task {task.task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending notification task: {e}")
            return None
    
    async def send_monitoring_task(
        self,
        target: str,
        check_type: str,
        parameters: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        correlation_id: Optional[str] = None
    ) -> Optional[TaskMessage]:
        """发送监控任务"""
        try:
            task = TaskMessage(
                task_type=TaskType.MONITORING,
                priority=priority,
                correlation_id=correlation_id,
                timeout=120,
                payload={
                    "target": target,
                    "check_type": check_type,
                    "parameters": parameters
                }
            )
            
            topic = "monitoring-tasks"
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                logger.info(f"Monitoring task {task.task_id} sent successfully")
                return task
            else:
                logger.error(f"Failed to send monitoring task {task.task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending monitoring task: {e}")
            return None
    
    async def send_analysis_task(
        self,
        data_source: str,
        analysis_type: str,
        parameters: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout: int = 300,
        correlation_id: Optional[str] = None
    ) -> Optional[TaskMessage]:
        """发送分析任务"""
        try:
            task = TaskMessage(
                task_type=TaskType.ANALYSIS,
                priority=priority,
                correlation_id=correlation_id,
                timeout=timeout,
                payload={
                    "data_source": data_source,
                    "analysis_type": analysis_type,
                    "parameters": parameters
                }
            )
            
            topic = "analysis-tasks"
            success = await self.client.send_message(
                topic=topic,
                message=task.to_json(),
                key=task.task_id
            )
            
            if success:
                logger.info(f"Analysis task {task.task_id} sent successfully")
                return task
            else:
                logger.error(f"Failed to send analysis task {task.task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error sending analysis task: {e}")
            return None
    
    async def send_batch_tasks(self, tasks: List[TaskMessage]) -> int:
        """批量发送任务"""
        success_count = 0
        
        for task in tasks:
            try:
                topic_map = {
                    TaskType.DIAGNOSIS: "diagnosis-tasks",
                    TaskType.EXECUTION: "execution-tasks",
                    TaskType.NOTIFICATION: "notification-tasks",
                    TaskType.MONITORING: "monitoring-tasks",
                    TaskType.ANALYSIS: "analysis-tasks"
                }
                
                topic = topic_map.get(task.task_type)
                if not topic:
                    logger.error(f"Unknown task type: {task.task_type}")
                    continue
                
                success = await self.client.send_message(
                    topic=topic,
                    message=task.to_json(),
                    key=task.task_id
                )
                
                if success:
                    success_count += 1
                    logger.debug(f"Task {task.task_id} sent successfully")
                else:
                    logger.error(f"Failed to send task {task.task_id}")
                    
            except Exception as e:
                logger.error(f"Error sending task {task.task_id}: {e}")
        
        logger.info(f"Batch send completed: {success_count}/{len(tasks)} tasks sent")
        return success_count


# 全局任务生产者实例
task_producer = TaskProducer()


async def get_task_producer() -> TaskProducer:
    """获取任务生产者实例"""
    return task_producer