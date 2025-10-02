"""
执行结果和状态模型
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    """执行状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ExecutionResult(BaseModel):
    """执行结果模型"""
    execution_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    command: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    
    # 执行信息
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    
    # 执行结果
    output: Optional[str] = None
    error: Optional[str] = None
    exit_code: Optional[int] = None
    
    # 元数据
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    environment: Dict[str, Any] = Field(default_factory=dict)
    timeout: int = Field(default=300)
    
    def mark_started(self):
        """标记执行开始"""
        self.status = ExecutionStatus.RUNNING
        self.started_at = datetime.now()
    
    def mark_completed(self, output: str, exit_code: int):
        """标记执行完成"""
        self.status = ExecutionStatus.COMPLETED
        self.completed_at = datetime.now()
        self.output = output
        self.exit_code = exit_code
        self._calculate_duration()
    
    def mark_failed(self, error: str, exit_code: int = None):
        """标记执行失败"""
        self.status = ExecutionStatus.FAILED
        self.completed_at = datetime.now()
        self.error = error
        self.exit_code = exit_code
        self._calculate_duration()
    
    def mark_timeout(self):
        """标记执行超时"""
        self.status = ExecutionStatus.TIMEOUT
        self.completed_at = datetime.now()
        self.error = f"Command timed out after {self.timeout} seconds"
        self._calculate_duration()
    
    def mark_cancelled(self):
        """标记执行取消"""
        self.status = ExecutionStatus.CANCELLED
        self.completed_at = datetime.now()
        self.error = "Execution was cancelled"
        self._calculate_duration()
    
    def _calculate_duration(self):
        """计算执行时长"""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            self.duration_ms = delta.total_seconds() * 1000
    
    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self.status == ExecutionStatus.RUNNING
    
    def is_completed(self) -> bool:
        """检查是否已完成"""
        return self.status in [
            ExecutionStatus.COMPLETED,
            ExecutionStatus.FAILED,
            ExecutionStatus.TIMEOUT,
            ExecutionStatus.CANCELLED
        ]
    
    def is_successful(self) -> bool:
        """检查是否成功"""
        return self.status == ExecutionStatus.COMPLETED and (self.exit_code == 0 or self.exit_code is None)


class CommandInfo(BaseModel):
    """命令信息模型"""
    command: str
    description: str
    category: str
    safe: bool = True
    requires_sudo: bool = False
    estimated_duration: int = 5  # 预估执行时间(秒)
    
    
class ExecutionStats(BaseModel):
    """执行统计模型"""
    total_executions: int = 0
    successful_executions: int = 0 
    failed_executions: int = 0
    average_duration_ms: float = 0.0
    active_executions: int = 0