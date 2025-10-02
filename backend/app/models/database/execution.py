"""
执行引擎相关数据模型
"""
from sqlalchemy import Column, String, Text, JSON, ForeignKey, Integer, Index, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.database.base import BaseModel
import enum


class ExecutionStatus(str, enum.Enum):
    """执行状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ActionType(str, enum.Enum):
    """操作类型枚举"""
    COMMAND = "command"
    SCRIPT = "script"
    CHECK = "check"
    ANALYSIS = "analysis"
    MONITORING = "monitoring"


class ExecutionStep(BaseModel):
    """执行步骤表"""
    __tablename__ = "execution_steps"
    
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("diagnosis_sessions.id", ondelete="CASCADE"),
        nullable=False,
        comment="会话ID"
    )
    step_sequence = Column(
        Integer,
        nullable=False,
        comment="步骤序号"
    )
    description = Column(
        Text,
        nullable=False,
        comment="步骤描述"
    )
    action_type = Column(
        Enum(ActionType),
        nullable=False,
        comment="操作类型"
    )
    action_config = Column(
        JSON,
        nullable=True,
        comment="操作配置"
    )
    execution_result = Column(
        JSON,
        nullable=True,
        comment="执行结果"
    )
    status = Column(
        Enum(ExecutionStatus),
        default=ExecutionStatus.PENDING,
        nullable=False,
        comment="执行状态"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="错误信息"
    )
    duration_ms = Column(
        Integer,
        nullable=True,
        comment="执行耗时（毫秒）"
    )
    
    # 关联关系
    session = relationship("DiagnosisSession", back_populates="execution_steps")
    execution_tasks = relationship(
        "ExecutionTask",
        back_populates="step",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<ExecutionStep(session_id='{self.session_id}', sequence={self.step_sequence})>"


class ExecutionTask(BaseModel):
    """执行任务表"""
    __tablename__ = "execution_tasks"
    
    step_id = Column(
        UUID(as_uuid=True),
        ForeignKey("execution_steps.id", ondelete="CASCADE"),
        nullable=False,
        comment="步骤ID"
    )
    task_name = Column(
        String(200),
        nullable=False,
        comment="任务名称"
    )
    command = Column(
        Text,
        nullable=False,
        comment="执行命令"
    )
    target_host = Column(
        String(100),
        nullable=True,
        comment="目标主机"
    )
    working_directory = Column(
        String(500),
        nullable=True,
        comment="工作目录"
    )
    environment_vars = Column(
        JSON,
        nullable=True,
        comment="环境变量"
    )
    timeout_seconds = Column(
        Integer,
        default=300,
        nullable=False,
        comment="超时时间（秒）"
    )
    status = Column(
        Enum(ExecutionStatus),
        default=ExecutionStatus.PENDING,
        nullable=False,
        comment="任务状态"
    )
    output = Column(
        Text,
        nullable=True,
        comment="执行输出"
    )
    error_output = Column(
        Text,
        nullable=True,
        comment="错误输出"
    )
    exit_code = Column(
        Integer,
        nullable=True,
        comment="退出代码"
    )
    pid = Column(
        Integer,
        nullable=True,
        comment="进程ID"
    )
    started_at = Column(
        String(50),
        nullable=True,
        comment="开始时间"
    )
    completed_at = Column(
        String(50),
        nullable=True,
        comment="完成时间"
    )
    
    # 关联关系
    step = relationship("ExecutionStep", back_populates="execution_tasks")
    
    def __repr__(self) -> str:
        return f"<ExecutionTask(id='{self.id}', status='{self.status}')>"


# 索引定义
Index("idx_execution_steps_session_sequence", ExecutionStep.session_id, ExecutionStep.step_sequence)
Index("idx_execution_steps_status", ExecutionStep.status)
Index("idx_execution_tasks_step_status", ExecutionTask.step_id, ExecutionTask.status)
Index("idx_execution_tasks_status_created", ExecutionTask.status, ExecutionTask.created_at)