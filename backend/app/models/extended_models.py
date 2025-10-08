"""
数据库扩展表结构定义

为智能运维系统添加新的数据库表结构，支持：
1. 智能体管理相关表
2. 知识库管理相关表
3. 执行历史相关表
4. 评价反馈相关表
5. 效果跟踪相关表
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from datetime import datetime

Base = declarative_base()


class Agent(Base):
    """智能体表"""
    __tablename__ = 'agents'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_type = Column(String(50), nullable=False)  # diagnosis, knowledge, execution, analysis
    name = Column(String(100), nullable=False)
    description = Column(Text)
    status = Column(String(20), default='active')  # active, inactive, maintenance
    capabilities = Column(JSON)  # 智能体能力配置
    configuration = Column(JSON)  # 智能体配置参数
    version = Column(String(20), default='1.0.0')
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    created_by = Column(String(100))
    metadata = Column(JSON)
    
    # 关联关系
    sessions = relationship("Session", back_populates="agent")
    collaborations = relationship("AgentCollaboration", foreign_keys="AgentCollaboration.agent_id")


class AgentCollaboration(Base):
    """智能体协作记录表"""
    __tablename__ = 'agent_collaborations'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id'), nullable=False)
    agent_id = Column(String(36), ForeignKey('agents.id'), nullable=False)
    partner_agent_id = Column(String(36), ForeignKey('agents.id'), nullable=False)
    collaboration_type = Column(String(50))  # request, response, delegation, notification
    message_content = Column(JSON)
    priority = Column(Integer, default=5)
    status = Column(String(20), default='pending')  # pending, processing, completed, failed
    start_time = Column(DateTime, default=func.now())
    end_time = Column(DateTime)
    duration_ms = Column(Integer)
    result = Column(JSON)
    metadata = Column(JSON)
    
    # 关联关系
    session = relationship("Session")
    agent = relationship("Agent", foreign_keys=[agent_id])
    partner_agent = relationship("Agent", foreign_keys=[partner_agent_id])


class KnowledgeCategory(Base):
    """知识分类表"""
    __tablename__ = 'knowledge_categories'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    category_name = Column(String(100), nullable=False)
    parent_id = Column(String(36), ForeignKey('knowledge_categories.id'))
    description = Column(Text)
    color = Column(String(7))  # 分类颜色 #RRGGBB
    icon = Column(String(50))  # 图标名称
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    parent = relationship("KnowledgeCategory", remote_side=[id])
    children = relationship("KnowledgeCategory")
    knowledge_items = relationship("KnowledgeItem", back_populates="category")


class KnowledgeItem(Base):
    """知识项表"""
    __tablename__ = 'knowledge_items'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    content_type = Column(String(50), default='markdown')  # markdown, json, text
    category_id = Column(String(36), ForeignKey('knowledge_categories.id'))
    tags = Column(JSON)  # 标签列表
    keywords = Column(Text)  # 关键词，用于搜索
    priority = Column(Integer, default=5)
    confidence_score = Column(Float, default=0.5)
    quality_score = Column(Float, default=0.5)
    usage_count = Column(Integer, default=0)
    positive_feedback_count = Column(Integer, default=0)
    negative_feedback_count = Column(Integer, default=0)
    average_rating = Column(Float, default=3.0)
    source = Column(String(100))  # manual, auto_generated, imported
    author = Column(String(100))
    reviewer = Column(String(100))
    review_status = Column(String(20), default='pending')  # pending, approved, rejected
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_used_at = Column(DateTime)
    metadata = Column(JSON)
    
    # 关联关系
    category = relationship("KnowledgeCategory", back_populates="knowledge_items")
    feedbacks = relationship("KnowledgeFeedback", back_populates="knowledge_item")
    usage_logs = relationship("KnowledgeUsageLog", back_populates="knowledge_item")


class KnowledgeFeedback(Base):
    """知识反馈表"""
    __tablename__ = 'knowledge_feedbacks'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_id = Column(String(36), ForeignKey('knowledge_items.id'), nullable=False)
    session_id = Column(String(36), ForeignKey('sessions.id'))
    user_id = Column(String(100))
    feedback_type = Column(String(50))  # quality, relevance, effectiveness, completeness
    rating = Column(Float)  # 1-5分
    comment = Column(Text)
    context = Column(JSON)  # 使用场景和上下文
    is_processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    knowledge_item = relationship("KnowledgeItem", back_populates="feedbacks")
    session = relationship("Session")


class KnowledgeUsageLog(Base):
    """知识使用日志表"""
    __tablename__ = 'knowledge_usage_logs'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_id = Column(String(36), ForeignKey('knowledge_items.id'), nullable=False)
    session_id = Column(String(36), ForeignKey('sessions.id'))
    user_id = Column(String(100))
    agent_id = Column(String(36), ForeignKey('agents.id'))
    usage_type = Column(String(50))  # search, recommendation, direct_access
    search_query = Column(Text)
    relevance_score = Column(Float)
    usage_duration_ms = Column(Integer)
    follow_up_actions = Column(JSON)
    problem_resolved = Column(Boolean)
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    knowledge_item = relationship("KnowledgeItem", back_populates="usage_logs")
    session = relationship("Session")
    agent = relationship("Agent")


class ExecutionHistory(Base):
    """执行历史表"""
    __tablename__ = 'execution_histories'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id'), nullable=False)
    agent_id = Column(String(36), ForeignKey('agents.id'))
    execution_type = Column(String(50))  # http_request, command, script, diagnosis
    target_system = Column(String(100))
    action_name = Column(String(200))
    action_description = Column(Text)
    parameters = Column(JSON)
    execution_method = Column(String(50))  # auto, manual, scheduled
    status = Column(String(20))  # pending, running, completed, failed, cancelled
    start_time = Column(DateTime, default=func.now())
    end_time = Column(DateTime)
    duration_ms = Column(Integer)
    request_data = Column(JSON)
    response_data = Column(JSON)
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    success_rate = Column(Float)
    verification_result = Column(JSON)
    impact_assessment = Column(JSON)
    created_by = Column(String(100))
    metadata = Column(JSON)
    
    # 关联关系
    session = relationship("Session")
    agent = relationship("Agent")


class ApiEndpoint(Base):
    """API端点表"""
    __tablename__ = 'api_endpoints'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    description = Column(Text)
    base_url = Column(String(500), nullable=False)
    endpoint_path = Column(String(500), nullable=False)
    http_method = Column(String(10), nullable=False)  # GET, POST, PUT, DELETE
    parameters = Column(JSON)  # 参数定义
    headers = Column(JSON)  # 请求头配置
    authentication = Column(JSON)  # 认证配置
    rate_limit = Column(JSON)  # 限流配置
    timeout_seconds = Column(Integer, default=30)
    retry_config = Column(JSON)  # 重试配置
    validation_rules = Column(JSON)  # 验证规则
    response_schema = Column(JSON)  # 响应格式定义
    system_type = Column(String(100))  # 系统类型
    category = Column(String(100))  # 接口分类
    priority = Column(Integer, default=5)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)


class UserEvaluation(Base):
    """用户评价表"""
    __tablename__ = 'user_evaluations'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id'), nullable=False)
    user_id = Column(String(100), nullable=False)
    evaluation_data = Column(JSON)  # 评价数据，包含各个维度的评分
    overall_score = Column(Float)  # 综合得分
    nps_score = Column(Integer)  # Net Promoter Score
    comments = Column(JSON)  # 各维度评论
    status = Column(String(20), default='pending')  # pending, completed, expired
    submission_time = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    session = relationship("Session")


class EffectivenessTracking(Base):
    """效果跟踪表"""
    __tablename__ = 'effectiveness_trackings'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id'), nullable=False)
    problem_description = Column(Text, nullable=False)
    solution_applied = Column(Text, nullable=False)
    tracking_metrics = Column(JSON)  # 跟踪指标配置
    baseline_values = Column(JSON)  # 基线值
    start_time = Column(DateTime, default=func.now())
    planned_end_time = Column(DateTime)
    actual_end_time = Column(DateTime)
    status = Column(String(20), default='active')  # active, completed, suspended, failed
    responsible_user = Column(String(100))
    tracking_frequency = Column(String(20), default='daily')
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    session = relationship("Session")
    measurements = relationship("EffectivenessMeasurement", back_populates="tracking")
    assessments = relationship("EffectivenessAssessment", back_populates="tracking")


class EffectivenessMeasurement(Base):
    """效果测量表"""
    __tablename__ = 'effectiveness_measurements'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tracking_id = Column(String(36), ForeignKey('effectiveness_trackings.id'), nullable=False)
    metric_id = Column(String(50), nullable=False)
    metric_name = Column(String(100))
    measured_value = Column(Float, nullable=False)
    measurement_unit = Column(String(20))
    measurement_method = Column(String(50))  # automated, manual, api, estimated
    data_source = Column(String(100))
    quality_score = Column(Float, default=1.0)  # 数据质量分数
    measurement_time = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    tracking = relationship("EffectivenessTracking", back_populates="measurements")


class EffectivenessAssessment(Base):
    """效果评估表"""
    __tablename__ = 'effectiveness_assessments'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tracking_id = Column(String(36), ForeignKey('effectiveness_trackings.id'), nullable=False)
    assessment_time = Column(DateTime, default=func.now())
    overall_effectiveness = Column(Float)  # 总体效果分数 0-1
    metric_scores = Column(JSON)  # 各指标得分
    trend_analysis = Column(JSON)  # 趋势分析结果
    improvement_percentage = Column(Float)  # 改善百分比
    confidence_level = Column(Float)  # 置信度
    insights = Column(JSON)  # 洞察列表
    recommendations = Column(JSON)  # 建议列表
    assessor = Column(String(100))  # 评估者
    assessment_method = Column(String(50), default='automated')
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    tracking = relationship("EffectivenessTracking", back_populates="assessments")


class Report(Base):
    """报告表"""
    __tablename__ = 'reports'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id'))
    report_type = Column(String(50), nullable=False)  # diagnosis, execution, summary, incident
    title = Column(String(200), nullable=False)
    content = Column(Text)  # 报告内容（HTML/Markdown）
    template_id = Column(String(100))  # 使用的模板ID
    generated_data = Column(JSON)  # 生成报告时的原始数据
    output_formats = Column(JSON)  # 输出格式列表
    file_paths = Column(JSON)  # 生成的文件路径
    status = Column(String(20), default='pending')  # pending, generating, completed, failed
    generation_time = Column(DateTime)
    generated_by = Column(String(100))
    recipients = Column(JSON)  # 报告接收者
    delivery_status = Column(JSON)  # 发送状态
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    session = relationship("Session")


class OptimizationTask(Base):
    """优化任务表"""
    __tablename__ = 'optimization_tasks'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_id = Column(String(36), ForeignKey('knowledge_items.id'))
    task_type = Column(String(50), nullable=False)  # update_content, remove_content, merge_content等
    priority = Column(Integer, default=5)
    reason = Column(Text)
    proposed_changes = Column(JSON)
    estimated_impact = Column(Float)
    status = Column(String(20), default='pending')  # pending, in_progress, completed, failed, cancelled
    assigned_to = Column(String(100))
    start_time = Column(DateTime)
    completion_time = Column(DateTime)
    execution_result = Column(JSON)
    actual_impact = Column(Float)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    knowledge_item = relationship("KnowledgeItem")


class SystemMetrics(Base):
    """系统指标表"""
    __tablename__ = 'system_metrics'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_category = Column(String(50), nullable=False)  # performance, availability, error, user
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(20))
    measurement_time = Column(DateTime, default=func.now())
    source_system = Column(String(100))
    collection_method = Column(String(50))  # automated, manual, api
    tags = Column(JSON)  # 标签，用于分组和过滤
    created_at = Column(DateTime, default=func.now())
    metadata = Column(JSON)


# 扩展原有Session表（如果需要的话）
class Session(Base):
    """会话表（扩展版）"""
    __tablename__ = 'sessions'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(100), nullable=False)
    agent_id = Column(String(36), ForeignKey('agents.id'))  # 主要负责的智能体
    problem_description = Column(Text)
    system_info = Column(JSON)
    organization_info = Column(JSON)
    primary_contact = Column(JSON)
    status = Column(String(20), default='active')  # active, completed, suspended, failed
    priority = Column(Integer, default=5)
    category = Column(String(100))
    tags = Column(JSON)
    diagnosis_result = Column(JSON)
    solution_applied = Column(JSON)
    effectiveness_tracking = Column(Boolean, default=False)
    user_satisfaction = Column(Float)
    resolution_time_minutes = Column(Integer)
    start_time = Column(DateTime, default=func.now())
    end_time = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    metadata = Column(JSON)
    
    # 关联关系
    agent = relationship("Agent", back_populates="sessions")
    
    
# 创建表的SQL脚本生成函数
def generate_create_tables_sql():
    """生成创建表的SQL脚本"""
    from sqlalchemy import create_engine
    from sqlalchemy.schema import CreateTable
    
    # 创建一个临时引擎用于生成SQL
    engine = create_engine('postgresql://user:pass@localhost/db', echo=False)
    
    sql_statements = []
    
    # 获取所有表的创建语句
    for table in Base.metadata.tables.values():
        create_table_sql = str(CreateTable(table).compile(engine))
        sql_statements.append(create_table_sql)
    
    return sql_statements


# 导出
__all__ = [
    'Base',
    'Agent',
    'AgentCollaboration', 
    'KnowledgeCategory',
    'KnowledgeItem',
    'KnowledgeFeedback',
    'KnowledgeUsageLog',
    'ExecutionHistory',
    'ApiEndpoint',
    'UserEvaluation',
    'EffectivenessTracking',
    'EffectivenessMeasurement',
    'EffectivenessAssessment',
    'Report',
    'OptimizationTask',
    'SystemMetrics',
    'Session',
    'generate_create_tables_sql'
]