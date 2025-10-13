"""
执行引擎API路由
"""
import asyncio
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.models.database import get_session, User
# from app.api.v1.auth import get_current_user  # 已移除认证
from app.core.logging import get_logger
from app.services.execution.execution_engine import get_execution_engine, ExecutionEngine
from app.services.queue.producer import get_task_producer, TaskProducer
from app.services.queue.task_queue import TaskPriority
from app.middleware.auth import require_auth

router = APIRouter()
logger = get_logger(__name__)


class ExecutionRequest(BaseModel):
    """执行请求模型"""
    command: str = Field(..., description="要执行的命令")
    environment: Dict[str, Any] = Field(default_factory=dict, description="执行环境")
    timeout: int = Field(default=300, description="超时时间(秒)")
    async_execution: bool = Field(default=False, description="是否异步执行")
    priority: TaskPriority = Field(default=TaskPriority.NORMAL, description="任务优先级")
    session_id: Optional[str] = Field(default=None, description="会话 ID")


class BatchExecutionRequest(BaseModel):
    """批量执行请求模型"""
    commands: List[ExecutionRequest] = Field(..., description="命令列表")
    sequential: bool = Field(default=True, description="是否顺序执行")
    stop_on_error: bool = Field(default=False, description="遇到错误是否停止")


class ExecutionResponse(BaseModel):
    """执行响应模型"""
    execution_id: str
    status: str
    command: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    output: Optional[str] = None
    error: Optional[str] = None
    exit_code: Optional[int] = None
    duration_ms: Optional[float] = None


@router.post("/execute", response_model=Dict[str, Any])
async def execute_command(
    request: ExecutionRequest,
    background_tasks: BackgroundTasks,
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    producer: TaskProducer = Depends(get_task_producer),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """执行单个命令"""
    try:
        logger.info(f"User {current_user.username} executing command: {request.command}")
        
        if request.async_execution:
            # 异步执行 - 发送到消息队列
            task = await producer.send_execution_task(
                command=request.command,
                environment=request.environment,
                session_id=request.session_id or str(uuid.uuid4()),
                user_id="anonymous",
                priority=request.priority,
                timeout=request.timeout
            )
            
            if task:
                return {
                    "code": 200,
                    "message": "命令已提交异步执行",
                    "data": {
                        "execution_id": task.task_id,
                        "status": "queued",
                        "command": request.command,
                        "async": True,
                        "submitted_at": task.created_at.isoformat()
                    }
                }
            else:
                raise HTTPException(status_code=500, detail="提交异步任务失败")
        else:
            # 同步执行
            result = await execution_engine.execute_command(
                command=request.command,
                environment=request.environment,
                timeout=request.timeout,
                user_id="anonymous",
                session_id=request.session_id
            )
            
            return {
                "code": 200,
                "message": "命令执行完成",
                "data": {
                    "execution_id": result.execution_id,
                    "status": result.status,
                    "command": result.command,
                    "output": result.output,
                    "error": result.error,
                    "exit_code": result.exit_code,
                    "duration_ms": result.duration_ms,
                    "started_at": result.started_at.isoformat(),
                    "completed_at": result.completed_at.isoformat() if result.completed_at else None,
                    "async": False
                }
            }
            
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=Dict[str, Any])
async def execute_batch_commands(
    request: BatchExecutionRequest,
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """批量执行命令"""
    try:
        logger.info(f"User {current_user.username} executing {len(request.commands)} commands")
        
        results = await execution_engine.execute_batch(
            commands=[{
                "command": cmd.command,
                "environment": cmd.environment,
                "timeout": cmd.timeout
            } for cmd in request.commands],
            sequential=request.sequential,
            stop_on_error=request.stop_on_error,
            user_id="anonymous"
        )
        
        return {
            "code": 200,
            "message": f"批量执行完成，共 {len(results)} 个命令",
            "data": {
                "batch_id": str(uuid.uuid4()),
                "total_commands": len(request.commands),
                "results": [{
                    "execution_id": result.execution_id,
                    "status": result.status,
                    "command": result.command,
                    "output": result.output,
                    "error": result.error,
                    "exit_code": result.exit_code,
                    "duration_ms": result.duration_ms
                } for result in results]
            }
        }
        
    except Exception as e:
        logger.error(f"Batch execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/result/{execution_id}", response_model=Dict[str, Any])
async def get_execution_result(
    execution_id: str,
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """获取执行结果"""
    try:
        result = await execution_engine.get_execution_result(execution_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="执行结果不存在")
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "execution_id": result.execution_id,
                "status": result.status,
                "command": result.command,
                "output": result.output,
                "error": result.error,
                "exit_code": result.exit_code,
                "duration_ms": result.duration_ms,
                "started_at": result.started_at.isoformat(),
                "completed_at": result.completed_at.isoformat() if result.completed_at else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get execution result: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history", response_model=Dict[str, Any])
async def get_execution_history(
    limit: int = 50,
    offset: int = 0,
    status: Optional[str] = None,
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """获取执行历史"""
    try:
        history = await execution_engine.get_execution_history(
            user_id="anonymous",
            limit=limit,
            offset=offset,
            status=status
        )
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "total": len(history),
                "limit": limit,
                "offset": offset,
                "executions": [{
                    "execution_id": result.execution_id,
                    "status": result.status,
                    "command": result.command,
                    "exit_code": result.exit_code,
                    "duration_ms": result.duration_ms,
                    "started_at": result.started_at.isoformat(),
                    "completed_at": result.completed_at.isoformat() if result.completed_at else None
                } for result in history]
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get execution history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop/{execution_id}", response_model=Dict[str, Any])
async def stop_execution(
    execution_id: str,
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    # current_user: User = Depends(get_current_user),  # 已移除认证
    db: AsyncSession = Depends(get_session)
):
    """停止执行"""
    try:
        success = await execution_engine.stop_execution(execution_id)
        
        if success:
            return {
                "code": 200,
                "message": f"执行 {execution_id} 已停止",
                "data": {"execution_id": execution_id, "stopped": True}
            }
        else:
            raise HTTPException(status_code=404, detail="执行不存在或已经停止")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to stop execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status", response_model=Dict[str, Any])
async def get_execution_status(
    execution_engine: ExecutionEngine = Depends(get_execution_engine),
    _: Dict = Depends(require_auth)
):
    """获取执行引擎状态"""
    try:
        status = await execution_engine.get_engine_status()
        
        return {
            "code": 200,
            "message": "success",
            "data": status
        }
        
    except Exception as e:
        logger.error(f"Failed to get execution status: {e}")
        raise HTTPException(status_code=500, detail=str(e))