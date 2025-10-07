"""
诊断会话相关的数据模式
"""
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from app.models.database.diagnosis import SessionStatus, MessageType
from app.models.database.execution import ExecutionStatus, ActionType
import uuid


class DiagnosisSessionCreate(BaseModel):
    """创建诊断会话请求"""
    problem_description: str = Field(..., min_length=10, max_length=2000, description="问题描述")
    initial_context: Optional[Dict[str, Any]] = Field(None, description="初始上下文信息")


class DiagnosisSessionResponse(BaseModel):
    """诊断会话响应"""
    id: str = Field(..., description="会话ID")
    problem_description: str = Field(..., description="问题描述")
    status: SessionStatus = Field(..., description="会话状态")
    initial_context: Optional[Dict[str, Any]] = Field(None, description="初始上下文")
    summary: Optional[str] = Field(None, description="会话总结")
    solution_steps: Optional[List[Dict[str, Any]]] = Field(None, description="解决方案步骤")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_uuid_to_str(cls, v: Union[str, uuid.UUID]) -> str:
        """将UUID转换为字符串"""
        if isinstance(v, uuid.UUID):
            return str(v)
        return v
    
    class Config:
        from_attributes = True


class SessionMessageCreate(BaseModel):
    """创建会话消息请求"""
    content: str = Field(..., min_length=1, max_length=5000, description="消息内容")
    message_type: MessageType = Field(default=MessageType.USER, description="消息类型")


class SessionMessageResponse(BaseModel):
    """会话消息响应"""
    id: str = Field(..., description="消息ID")
    session_id: str = Field(..., description="会话ID")
    message_type: MessageType = Field(..., description="消息类型")
    content: str = Field(..., description="消息内容")
    metadata: Optional[Dict[str, Any]] = Field(None, description="消息元数据", alias="message_metadata")
    token_count: Optional[int] = Field(None, description="Token数量")
    model_name: Optional[str] = Field(None, description="模型名称")
    created_at: datetime = Field(..., description="创建时间")
    
    @field_validator('id', 'session_id', mode='before')
    @classmethod
    def convert_uuid_to_str(cls, v: Union[str, uuid.UUID]) -> str:
        """将UUID转换为字符串"""
        if isinstance(v, uuid.UUID):
            return str(v)
        return v
    
    class Config:
        from_attributes = True
        populate_by_name = True  # 允许使用字段名和别名


class StreamChatRequest(BaseModel):
    """流式对话请求"""
    message: str = Field(..., min_length=1, max_length=5000, description="用户消息")
    message_type: MessageType = Field(default=MessageType.USER, description="消息类型")
    context: Optional[Dict[str, Any]] = Field(None, description="额外上下文")


class ExecutionFeedbackRequest(BaseModel):
    """执行反馈请求"""
    step_id: str = Field(..., description="执行步骤ID")
    execution_type: str = Field(..., description="执行类型")
    execution_result: Dict[str, Any] = Field(..., description="执行结果")


class ExecutionStepResponse(BaseModel):
    """执行步骤响应"""
    id: str = Field(..., description="步骤ID")
    session_id: str = Field(..., description="会话ID")
    step_sequence: int = Field(..., description="步骤序号")
    description: str = Field(..., description="步骤描述")
    action_type: ActionType = Field(..., description="操作类型")
    action_config: Optional[Dict[str, Any]] = Field(None, description="操作配置")
    execution_result: Optional[Dict[str, Any]] = Field(None, description="执行结果")
    status: ExecutionStatus = Field(..., description="执行状态")
    error_message: Optional[str] = Field(None, description="错误信息")
    duration_ms: Optional[int] = Field(None, description="执行耗时")
    created_at: datetime = Field(..., description="创建时间")
    
    @field_validator('id', 'session_id', mode='before')
    @classmethod
    def convert_uuid_to_str(cls, v: Union[str, uuid.UUID]) -> str:
        """将UUID转换为字符串"""
        if isinstance(v, uuid.UUID):
            return str(v)
        return v
    
    class Config:
        from_attributes = True


class DiagnosisSessionDetail(BaseModel):
    """诊断会话详情"""
    session: DiagnosisSessionResponse = Field(..., description="会话信息")
    messages: List[SessionMessageResponse] = Field(default=[], description="消息列表")
    execution_steps: List[ExecutionStepResponse] = Field(default=[], description="执行步骤")


class SessionListResponse(BaseModel):
    """会话列表响应"""
    sessions: List[DiagnosisSessionResponse] = Field(..., description="会话列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="页码")
    size: int = Field(..., description="每页大小")


class DiagnosisAnalysis(BaseModel):
    """诊断分析结果"""
    analysis: str = Field(..., description="分析内容")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度")
    possible_causes: List[str] = Field(default=[], description="可能原因")
    suggested_actions: List[Dict[str, Any]] = Field(default=[], description="建议操作")
    estimated_resolution_time: Optional[str] = Field(None, description="预计解决时间")


class StreamEvent(BaseModel):
    """流式事件"""
    type: str = Field(..., description="事件类型")
    data: Any = Field(..., description="事件数据")
    session_id: str = Field(..., description="会话ID")
    timestamp: float = Field(..., description="时间戳")