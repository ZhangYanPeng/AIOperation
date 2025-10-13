"""
知识库相关数据模型
"""
from sqlalchemy import Column, String, Text, JSON, Integer, Index, Enum, ForeignKey, Float, DateTime
from sqlalchemy.orm import relationship
from app.models.database.base import BaseModelWithSoftDelete
import enum
from datetime import datetime


class DocumentType(str, enum.Enum):
    """文档类型枚举"""
    TEXT = "text"
    PDF = "pdf"
    WORD = "word"
    MARKDOWN = "markdown"
    HTML = "html"
    CODE = "code"


class AgentType(str, enum.Enum):
    """智能体类型枚举"""
    DIAGNOSIS = "diagnosis"          # 诊断智能体
    EXECUTION = "execution"          # 执行智能体
    KNOWLEDGE = "knowledge"          # 知识智能体
    ANALYSIS = "analysis"            # 分析智能体
    CLASSIFICATION = "classification"  # 分类智能体


class KnowledgeCategory(str, enum.Enum):
    """知识库分类枚举"""
    DIAGNOSIS_KNOWLEDGE = "diagnosis_knowledge"          # 诊断知识库
    EXECUTION_KNOWLEDGE = "execution_knowledge"          # 执行知识库
    KNOWLEDGE_MANAGEMENT = "knowledge_management"        # 知识管理库
    ANALYSIS_KNOWLEDGE = "analysis_knowledge"            # 分析知识库
    CLASSIFICATION_KNOWLEDGE = "classification_knowledge"  # 分类知识库


class ChunkType(str, enum.Enum):
    """分块类型枚举"""
    SYMPTOM_DESCRIPTION = "symptom_description"      # 故障现象描述
    TROUBLESHOOTING_STEP = "troubleshooting_step"    # 排查步骤
    SOLUTION = "solution"                            # 解决方案
    API_ENDPOINT = "api_endpoint"                    # API端点
    OPERATION_GUIDE = "operation_guide"              # 操作指南
    ANALYSIS_METHOD = "analysis_method"              # 分析方法
    BEST_PRACTICE = "best_practice"                  # 最佳实践
    DEFAULT_CHUNK = "default_chunk"                  # 默认分块


class DocumentStatus(str, enum.Enum):
    """文档状态枚举"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class KnowledgeDocument(BaseModelWithSoftDelete):
    """知识库文档表"""
    __tablename__ = "knowledge_documents"
    
    title = Column(
        String(500),
        nullable=False,
        comment="文档标题"
    )
    content = Column(
        Text,
        nullable=True,
        comment="文档内容"
    )
    file_path = Column(
        String(1000),
        nullable=True,
        comment="文件路径"
    )
    file_size = Column(
        Integer,
        nullable=True,
        comment="文件大小（字节）"
    )
    file_hash = Column(
        String(64),
        nullable=True,
        index=True,
        comment="文件哈希值"
    )
    document_type = Column(
        Enum(DocumentType),
        nullable=False,
        comment="文档类型"
    )
    category = Column(
        Enum(KnowledgeCategory),
        nullable=True,
        index=True,
        comment="知识库分类"
    )
    agent_type = Column(
        Enum(AgentType),
        nullable=True,
        index=True,
        comment="目标智能体类型"
    )
    subcategory = Column(
        String(100),
        nullable=True,
        comment="子分类"
    )
    priority = Column(
        Integer,
        default=1,
        comment="优先级(1-5)"
    )
    quality_score = Column(
        Float,
        default=0.0,
        comment="质量评分"
    )
    access_count = Column(
        Integer,
        default=0,
        comment="访问次数"
    )
    last_accessed_at = Column(
        DateTime,
        nullable=True,
        comment="最后访问时间"
    )
    tags = Column(
        JSON,
        nullable=True,
        comment="文档标签"
    )
    status = Column(
        Enum(DocumentStatus),
        default=DocumentStatus.UPLOADING,
        nullable=False,
        comment="文档状态"
    )
    doc_metadata = Column(
        JSON,
        nullable=True,
        comment="文档元数据"
    )
    summary = Column(
        Text,
        nullable=True,
        comment="文档摘要"
    )
    keywords = Column(
        JSON,
        nullable=True,
        comment="关键词列表"
    )
    chunk_count = Column(
        Integer,
        default=0,
        nullable=False,
        comment="分片数量"
    )
    
    # 关联关系
    chunks = relationship(
        "KnowledgeChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<KnowledgeDocument(title='{self.title}', type='{self.document_type}')>"


class KnowledgeChunk(BaseModelWithSoftDelete):
    """知识库分片表"""
    __tablename__ = "knowledge_chunks"
    
    document_id = Column(
        String(50),
        ForeignKey("knowledge_documents.id"),
        nullable=False,
        index=True,
        comment="文档ID"
    )
    chunk_index = Column(
        Integer,
        nullable=False,
        comment="分片索引"
    )
    content = Column(
        Text,
        nullable=False,
        comment="分片内容"
    )
    content_hash = Column(
        String(64),
        nullable=False,
        index=True,
        comment="内容哈希值"
    )
    token_count = Column(
        Integer,
        nullable=True,
        comment="Token数量"
    )
    char_count = Column(
        Integer,
        nullable=False,
        comment="字符数量"
    )
    vector_embedding = Column(
        JSON,
        nullable=True,
        comment="向量嵌入（存储向量ID）"
    )
    chunk_type = Column(
        Enum(ChunkType),
        default=ChunkType.DEFAULT_CHUNK,
        nullable=False,
        comment="分块类型"
    )
    chunk_metadata = Column(
        JSON,
        nullable=True,
        comment="分片元数据"
    )
    weight = Column(
        Float,
        default=1.0,
        comment="分块权重"
    )
    keywords = Column(
        JSON,
        nullable=True,
        comment="关键词列表"
    )
    
    # 关联关系
    document = relationship("KnowledgeDocument", back_populates="chunks")
    
    def __repr__(self) -> str:
        return f"<KnowledgeChunk(document_id='{self.document_id}', index={self.chunk_index})>"


# 索引定义
Index("idx_knowledge_documents_category_agent", KnowledgeDocument.category, KnowledgeDocument.agent_type)
Index("idx_knowledge_documents_category_status", KnowledgeDocument.category, KnowledgeDocument.status)
Index("idx_knowledge_documents_type_status", KnowledgeDocument.document_type, KnowledgeDocument.status)
Index("idx_knowledge_documents_hash", KnowledgeDocument.file_hash)
Index("idx_knowledge_documents_quality", KnowledgeDocument.quality_score.desc())
Index("idx_knowledge_documents_access", KnowledgeDocument.access_count.desc())
Index("idx_knowledge_chunks_document_index", KnowledgeChunk.document_id, KnowledgeChunk.chunk_index)
Index("idx_knowledge_chunks_hash", KnowledgeChunk.content_hash)
Index("idx_knowledge_chunks_type_weight", KnowledgeChunk.chunk_type, KnowledgeChunk.weight.desc())


class AgentCategoryMapping(BaseModelWithSoftDelete):
    """智能体分类映射表"""
    __tablename__ = "agent_category_mappings"
    
    agent_type = Column(
        Enum(AgentType),
        nullable=False,
        index=True,
        comment="智能体类型"
    )
    allowed_categories = Column(
        JSON,
        nullable=False,
        comment="允许访问的知识库分类列表"
    )
    priority_order = Column(
        JSON,
        nullable=True,
        comment="分类优先级顺序"
    )
    search_restrictions = Column(
        JSON,
        nullable=True,
        comment="搜索限制条件"
    )
    description = Column(
        Text,
        nullable=True,
        comment="映射规则描述"
    )
    is_active = Column(
        Integer,
        default=1,
        comment="是否激活(1激活,0禁用)"
    )
    
    def __repr__(self) -> str:
        return f"<AgentCategoryMapping(agent_type='{self.agent_type}', categories={self.allowed_categories})>"


class DocumentProcessingRule(BaseModelWithSoftDelete):
    """文档处理规则表"""
    __tablename__ = "document_processing_rules"
    
    rule_name = Column(
        String(100),
        nullable=False,
        comment="规则名称"
    )
    document_pattern = Column(
        String(200),
        nullable=True,
        comment="文档名称模式匹配"
    )
    content_pattern = Column(
        Text,
        nullable=True,
        comment="内容模式匹配"
    )
    suggested_category = Column(
        Enum(KnowledgeCategory),
        nullable=True,
        comment="建议分类"
    )
    suggested_agent_type = Column(
        Enum(AgentType),
        nullable=True,
        comment="建议智能体类型"
    )
    chunk_strategy = Column(
        String(50),
        default="semantic_chunking",
        comment="分块策略"
    )
    chunk_size = Column(
        Integer,
        default=1000,
        comment="分块大小"
    )
    chunk_overlap = Column(
        Integer,
        default=200,
        comment="分块重叠"
    )
    weight_multiplier = Column(
        Float,
        default=1.0,
        comment="权重倍数"
    )
    rule_priority = Column(
        Integer,
        default=1,
        comment="规则优先级"
    )
    is_active = Column(
        Integer,
        default=1,
        comment="是否激活"
    )
    
    def __repr__(self) -> str:
        return f"<DocumentProcessingRule(name='{self.rule_name}', category='{self.suggested_category}')>"


class KnowledgeSearchLog(BaseModelWithSoftDelete):
    """知识搜索日志表"""
    __tablename__ = "knowledge_search_logs"
    
    session_id = Column(
        String(50),
        nullable=True,
        index=True,
        comment="会话ID"
    )
    agent_type = Column(
        Enum(AgentType),
        nullable=True,
        index=True,
        comment="搜索的智能体类型"
    )
    query = Column(
        Text,
        nullable=False,
        comment="搜索查询"
    )
    category_filter = Column(
        JSON,
        nullable=True,
        comment="分类过滤条件"
    )
    results_count = Column(
        Integer,
        default=0,
        comment="结果数量"
    )
    search_time_ms = Column(
        Integer,
        nullable=True,
        comment="搜索耗时(毫秒)"
    )
    success = Column(
        Integer,
        default=1,
        comment="是否成功(1成功,0失败)"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="错误信息"
    )
    
    def __repr__(self) -> str:
        return f"<KnowledgeSearchLog(agent_type='{self.agent_type}', query='{self.query[:50]}')>"