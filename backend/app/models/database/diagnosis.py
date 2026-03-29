"""
诊断会话相关数据模型
"""
from sqlalchemy import Column, String, Text, JSON, ForeignKey, Integer, Index, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.database.base import BaseModel
import enum


class SessionStatus(str, enum.Enum):
    """会话状态枚举"""
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MessageType(str, enum.Enum):
    """消息类型枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    EXECUTION = "execution"
    EXECUTION_RESULT = "execution_result"
    ERROR = "error"


class DiagnosisSession(BaseModel):
    """诊断会话表"""
    __tablename__ = "diagnosis_sessions"
    
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="用户ID"
    )
    problem_description = Column(
        Text,
        nullable=False,
        comment="问题描述"
    )
    initial_context = Column(
        JSON,
        nullable=True,
        comment="初始上下文信息"
    )
    status = Column(
        Enum(SessionStatus),
        default=SessionStatus.ACTIVE,
        nullable=False,
        comment="会话状态"
    )
    summary = Column(
        Text,
        nullable=True,
        comment="会话总结"
    )
    solution_steps = Column(
        JSON,
        nullable=True,
        comment="解决方案步骤"
    )
    session_metadata = Column(
        JSON,
        nullable=True,
        comment="会话元数据"
    )
    
    # 关联关系
    user = relationship("User", back_populates="diagnosis_sessions")
    messages = relationship(
        "SessionMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SessionMessage.created_at"
    )
    execution_steps = relationship(
        "ExecutionStep",
        back_populates="session",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<DiagnosisSession(id='{self.id}', status='{self.status}')>"


class SessionMessage(BaseModel):
    """会话消息表"""
    __tablename__ = "session_messages"
    
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("diagnosis_sessions.id", ondelete="CASCADE"),
        nullable=False,
        comment="会话ID"
    )
    message_type = Column(
        Enum(MessageType),
        nullable=False,
        comment="消息类型"
    )
    content = Column(
        Text,
        nullable=False,
        comment="消息内容"
    )
    message_metadata = Column(
        JSON,
        nullable=True,
        comment="消息元数据"
    )
    token_count = Column(
        Integer,
        nullable=True,
        comment="Token数量"
    )
    model_name = Column(
        String(100),
        nullable=True,
        comment="使用的模型名称"
    )
    
    # 关联关系
    session = relationship("DiagnosisSession", back_populates="messages")
    
    def __repr__(self) -> str:
        return f"<SessionMessage(session_id='{self.session_id}', type='{self.message_type}')>"


# 索引定义
Index("idx_diagnosis_sessions_user_status", DiagnosisSession.user_id, DiagnosisSession.status)
Index("idx_diagnosis_sessions_created", DiagnosisSession.created_at.desc())
Index("idx_session_messages_session_created", SessionMessage.session_id, SessionMessage.created_at)