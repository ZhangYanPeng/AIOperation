"""
消息队列管理API
"""

from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.services.queue.kafka_client import get_kafka_client, KafkaClient
from app.services.queue.producer import get_task_producer, TaskProducer
from app.services.queue.consumer import get_consumer_manager, ConsumerManager
from app.services.queue.task_queue import TaskMessage, TaskType, TaskPriority
from app.middleware.auth import require_auth

router = APIRouter(prefix="/queue", tags=["消息队列"])


class TaskRequest(BaseModel):
    """任务请求模型"""
    task_type: TaskType
    priority: TaskPriority = TaskPriority.NORMAL
    payload: Dict[str, Any]
    timeout: int = 300
    session_id: str = None
    user_id: str = None


class ConsumerStartRequest(BaseModel):
    """消费者启动请求"""
    consumer_id: str
    topics: List[str]
    group_id: str = None


@router.get("/health")
async def get_queue_health(
    kafka_client: KafkaClient = Depends(get_kafka_client)
):
    """获取消息队列健康状态"""
    try:
        health_status = await kafka_client.health_check()
        return {
            "code": 200,
            "message": "success",
            "data": health_status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks")
async def enqueue_task(
    request: TaskRequest,
    producer: TaskProducer = Depends(get_task_producer),
    _: Dict = Depends(require_auth)
):
    """发送任务到队列"""
    try:
        # 创建任务消息
        task = TaskMessage(
            task_type=request.task_type,
            priority=request.priority,
            payload=request.payload,
            timeout=request.timeout,
            session_id=request.session_id,
            user_id=request.user_id
        )
        
        # 根据任务类型选择发送方法
        result = None
        if request.task_type == TaskType.DIAGNOSIS:
            result = await producer.send_diagnosis_task(
                session_id=request.session_id,
                user_id=request.user_id,
                query=request.payload.get("query", ""),
                context=request.payload.get("context", {}),
                priority=request.priority
            )
        elif request.task_type == TaskType.EXECUTION:
            result = await producer.send_execution_task(
                command=request.payload.get("command", ""),
                environment=request.payload.get("environment", {}),
                session_id=request.session_id,
                user_id=request.user_id,
                priority=request.priority,
                timeout=request.timeout
            )
        elif request.task_type == TaskType.NOTIFICATION:
            result = await producer.send_notification_task(
                recipient=request.payload.get("recipient", ""),
                message=request.payload.get("message", ""),
                notification_type=request.payload.get("type", "info"),
                channel=request.payload.get("channel", "websocket"),
                priority=request.priority
            )
        elif request.task_type == TaskType.MONITORING:
            result = await producer.send_monitoring_task(
                target=request.payload.get("target", ""),
                check_type=request.payload.get("check_type", ""),
                parameters=request.payload.get("parameters", {}),
                priority=request.priority
            )
        elif request.task_type == TaskType.ANALYSIS:
            result = await producer.send_analysis_task(
                data_source=request.payload.get("data_source", ""),
                analysis_type=request.payload.get("analysis_type", ""),
                parameters=request.payload.get("parameters", {}),
                priority=request.priority,
                timeout=request.timeout
            )
        
        if result:
            return {
                "code": 200,
                "message": "任务发送成功",
                "data": {
                    "task_id": result.task_id,
                    "task_type": result.task_type,
                    "status": result.status,
                    "created_at": result.created_at.isoformat()
                }
            }
        else:
            raise HTTPException(status_code=500, detail="任务发送失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consumers/start")
async def start_consumer(
    request: ConsumerStartRequest,
    consumer_manager: ConsumerManager = Depends(get_consumer_manager),
    _: Dict = Depends(require_auth)
):
    """启动消费者"""
    try:
        await consumer_manager.start_consumer(
            consumer_id=request.consumer_id,
            topics=request.topics,
            group_id=request.group_id
        )
        
        return {
            "code": 200,
            "message": f"消费者 {request.consumer_id} 启动成功",
            "data": {
                "consumer_id": request.consumer_id,
                "topics": request.topics,
                "group_id": request.group_id
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consumers/{consumer_id}/stop")
async def stop_consumer(
    consumer_id: str,
    consumer_manager: ConsumerManager = Depends(get_consumer_manager),
    _: Dict = Depends(require_auth)
):
    """停止消费者"""
    try:
        await consumer_manager.stop_consumer(consumer_id)
        
        return {
            "code": 200,
            "message": f"消费者 {consumer_id} 已停止",
            "data": {"consumer_id": consumer_id}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/consumers")
async def get_consumers_status(
    consumer_manager: ConsumerManager = Depends(get_consumer_manager),
    _: Dict = Depends(require_auth) 
):
    """获取所有消费者状态"""
    try:
        status = consumer_manager.get_consumer_status()
        
        return {
            "code": 200,
            "message": "success",
            "data": status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consumers/stop-all")
async def stop_all_consumers(
    consumer_manager: ConsumerManager = Depends(get_consumer_manager),
    _: Dict = Depends(require_auth)
):
    """停止所有消费者"""
    try:
        await consumer_manager.stop_all_consumers()
        
        return {
            "code": 200,
            "message": "所有消费者已停止",
            "data": {}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))