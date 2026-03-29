"""
任务消费者 - 负责处理队列中的任务
"""

import asyncio
import logging
from typing import Dict, Any, Callable, Optional, List
from datetime import datetime
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaError

from app.services.queue.kafka_client import kafka_client
from app.services.queue.task_queue import TaskMessage, TaskType, TaskStatus

logger = logging.getLogger(__name__)


class TaskHandler:
    """任务处理器基类"""
    
    async def handle(self, task: TaskMessage) -> Dict[str, Any]:
        """处理任务 - 子类需要实现此方法"""
        raise NotImplementedError("Subclasses must implement handle method")
    
    async def on_success(self, task: TaskMessage, result: Dict[str, Any]):
        """任务成功回调"""
        logger.info(f"Task {task.task_id} completed successfully")
    
    async def on_failure(self, task: TaskMessage, error: Exception):
        """任务失败回调"""
        logger.error(f"Task {task.task_id} failed: {error}")
    
    async def on_timeout(self, task: TaskMessage):
        """任务超时回调"""
        logger.warning(f"Task {task.task_id} timed out")


class DiagnosisTaskHandler(TaskHandler):
    """诊断任务处理器"""
    
    async def handle(self, task: TaskMessage) -> Dict[str, Any]:
        """处理诊断任务"""
        try:
            query = task.payload.get("query", "")
            context = task.payload.get("context", {})
            session_id = task.payload.get("session_id")
            
            # 模拟诊断处理逻辑
            logger.info(f"Processing diagnosis task for query: {query}")
            
            # 这里应该调用实际的诊断服务
            # 例如: diagnosis_service.process_query(query, context)
            
            # 模拟处理时间
            await asyncio.sleep(1)
            
            result = {
                "diagnosis_id": f"diag_{task.task_id}",
                "query": query,
                "recommendations": [
                    "检查系统日志",
                    "验证网络连接",
                    "重启相关服务"
                ],
                "confidence": 0.85,
                "processed_at": datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing diagnosis task: {e}")
            raise


class ExecutionTaskHandler(TaskHandler):
    """执行任务处理器"""
    
    async def handle(self, task: TaskMessage) -> Dict[str, Any]:
        """处理执行任务"""
        try:
            command = task.payload.get("command", "")
            environment = task.payload.get("environment", {})
            session_id = task.payload.get("session_id")
            
            logger.info(f"Processing execution task for command: {command}")
            
            # 这里应该调用实际的执行引擎
            # 例如: execution_service.execute_command(command, environment)
            
            # 模拟执行时间
            await asyncio.sleep(2)
            
            result = {
                "execution_id": f"exec_{task.task_id}",
                "command": command,
                "status": "success",
                "output": f"Command '{command}' executed successfully",
                "exit_code": 0,
                "executed_at": datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing execution task: {e}")
            raise


class NotificationTaskHandler(TaskHandler):
    """通知任务处理器"""
    
    async def handle(self, task: TaskMessage) -> Dict[str, Any]:
        """处理通知任务"""
        try:
            recipient = task.payload.get("recipient", "")
            message = task.payload.get("message", "")
            notification_type = task.payload.get("type", "info")
            channel = task.payload.get("channel", "websocket")
            
            logger.info(f"Processing notification task for recipient: {recipient}")
            
            # 这里应该调用实际的通知服务
            # 例如: notification_service.send_notification(recipient, message, channel)
            
            # 模拟发送时间
            await asyncio.sleep(0.5)
            
            result = {
                "notification_id": f"notif_{task.task_id}",
                "recipient": recipient,
                "message": message,
                "type": notification_type,
                "channel": channel,
                "status": "sent",
                "sent_at": datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing notification task: {e}")
            raise


class TaskConsumer:
    """任务消费者"""
    
    def __init__(self, group_id: str):
        self.group_id = group_id
        self.client = kafka_client
        self.consumers: Dict[str, AIOKafkaConsumer] = {}
        self.handlers: Dict[TaskType, TaskHandler] = {}
        self._running = False
        self._tasks: List[asyncio.Task] = []
        
        # 注册默认处理器
        self.register_handler(TaskType.DIAGNOSIS, DiagnosisTaskHandler())
        self.register_handler(TaskType.EXECUTION, ExecutionTaskHandler())
        self.register_handler(TaskType.NOTIFICATION, NotificationTaskHandler())
    
    def register_handler(self, task_type: TaskType, handler: TaskHandler):
        """注册任务处理器"""
        self.handlers[task_type] = handler
        logger.info(f"Registered handler for task type: {task_type}")
    
    async def start_consuming(self, topics: List[str]):
        """开始消费指定主题的消息"""
        try:
            for topic in topics:
                consumer = await self.client.create_consumer(
                    topics=[topic],
                    group_id=f"{self.group_id}_{topic}",
                    auto_offset_reset='latest'
                )
                
                if consumer:
                    self.consumers[topic] = consumer
                    # 为每个主题创建消费任务
                    task = asyncio.create_task(
                        self._consume_topic(topic, consumer)
                    )
                    self._tasks.append(task)
                    logger.info(f"Started consuming topic: {topic}")
                else:
                    logger.error(f"Failed to create consumer for topic: {topic}")
            
            self._running = True
            logger.info(f"Consumer {self.group_id} started for topics: {topics}")
            
        except Exception as e:
            logger.error(f"Error starting consumer: {e}")
            await self.stop_consuming()
    
    async def stop_consuming(self):
        """停止消费"""
        self._running = False
        
        # 停止所有消费任务
        for task in self._tasks:
            task.cancel()
        
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        
        # 停止所有消费者
        for topic, consumer in self.consumers.items():
            try:
                await consumer.stop()
                logger.info(f"Stopped consumer for topic: {topic}")
            except Exception as e:
                logger.error(f"Error stopping consumer for topic {topic}: {e}")
        
        self.consumers.clear()
        self._tasks.clear()
        logger.info(f"Consumer {self.group_id} stopped")
    
    async def _consume_topic(self, topic: str, consumer: AIOKafkaConsumer):
        """消费指定主题的消息"""
        try:
            async for msg in consumer:
                if not self._running:
                    break
                
                try:
                    # 解析任务消息
                    task = TaskMessage.from_json(msg.value)
                    logger.debug(f"Received task {task.task_id} from topic {topic}")
                    
                    # 检查任务是否过期
                    if task.is_expired():
                        logger.warning(f"Task {task.task_id} is expired, skipping")
                        continue
                    
                    # 处理任务
                    await self._process_task(task)
                    
                except Exception as e:
                    logger.error(f"Error processing message from topic {topic}: {e}")
                    
        except asyncio.CancelledError:
            logger.info(f"Consumer task for topic {topic} cancelled")
        except KafkaError as e:
            logger.error(f"Kafka error in topic {topic} consumer: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in topic {topic} consumer: {e}")
    
    async def _process_task(self, task: TaskMessage):
        """处理单个任务"""
        handler = self.handlers.get(task.task_type)
        if not handler:
            logger.error(f"No handler registered for task type: {task.task_type}")
            return
        
        # 标记任务开始处理
        task.mark_started(self.group_id)
        
        try:
            # 执行任务处理
            result = await handler.handle(task)
            
            # 标记任务完成
            task.mark_completed(result)
            await handler.on_success(task, result)
            
        except Exception as e:
            # 标记任务失败
            task.mark_failed(str(e))
            await handler.on_failure(task, e)
            
            # 检查是否需要重试
            if task.should_retry():
                logger.info(f"Task {task.task_id} will be retried ({task.retry_count}/{task.max_retries})")
                # 这里可以重新入队或延迟重试
            else:
                logger.error(f"Task {task.task_id} failed permanently after {task.retry_count} retries")
                # 发送到死信队列
                from app.services.queue.task_queue import task_queue
                await task_queue.send_to_dlq(task)


class ConsumerManager:
    """消费者管理器"""
    
    def __init__(self):
        self.consumers: Dict[str, TaskConsumer] = {}
    
    async def start_consumer(
        self, 
        consumer_id: str, 
        topics: List[str],
        group_id: Optional[str] = None
    ):
        """启动消费者"""
        if consumer_id in self.consumers:
            logger.warning(f"Consumer {consumer_id} already exists")
            return
        
        group_id = group_id or f"consumer_group_{consumer_id}"
        consumer = TaskConsumer(group_id)
        
        await consumer.start_consuming(topics)
        self.consumers[consumer_id] = consumer
        
        logger.info(f"Started consumer {consumer_id} for topics {topics}")
    
    async def stop_consumer(self, consumer_id: str):
        """停止消费者"""
        if consumer_id not in self.consumers:
            logger.warning(f"Consumer {consumer_id} not found")
            return
        
        consumer = self.consumers[consumer_id]
        await consumer.stop_consuming()
        del self.consumers[consumer_id]
        
        logger.info(f"Stopped consumer {consumer_id}")
    
    async def stop_all_consumers(self):
        """停止所有消费者"""
        for consumer_id in list(self.consumers.keys()):
            await self.stop_consumer(consumer_id)
    
    def get_consumer_status(self) -> Dict[str, Dict[str, Any]]:
        """获取消费者状态"""
        status = {}
        for consumer_id, consumer in self.consumers.items():
            status[consumer_id] = {
                "group_id": consumer.group_id,
                "topics": list(consumer.consumers.keys()),
                "running": consumer._running,
                "task_count": len(consumer._tasks)
            }
        return status


# 全局消费者管理器实例
consumer_manager = ConsumerManager()


async def get_consumer_manager() -> ConsumerManager:
    """获取消费者管理器实例"""
    return consumer_manager