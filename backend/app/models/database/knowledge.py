"""
知识库相关数据模型
"""
from sqlalchemy import Column, String, Text, JSON, Integer, Index, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.models.database.base import BaseModelWithSoftDelete
import enum


class DocumentType(str, enum.Enum):
    """文档类型枚举"""
    TEXT = "text"
    PDF = "pdf"
    WORD = "word"
    MARKDOWN = "markdown"
    HTML = "html"
    CODE = "code"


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
        String(100),
        nullable=True,
        index=True,
        comment="文档分类"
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
    chunk_metadata = Column(
        JSON,
        nullable=True,
        comment="分片元数据"
    )
    
    # 关联关系
    document = relationship("KnowledgeDocument", back_populates="chunks")
    
    def __repr__(self) -> str:
        return f"<KnowledgeChunk(document_id='{self.document_id}', index={self.chunk_index})>"


# 索引定义
Index("idx_knowledge_documents_category_status", KnowledgeDocument.category, KnowledgeDocument.status)
Index("idx_knowledge_documents_type_status", KnowledgeDocument.document_type, KnowledgeDocument.status)
Index("idx_knowledge_documents_hash", KnowledgeDocument.file_hash)
Index("idx_knowledge_chunks_document_index", KnowledgeChunk.document_id, KnowledgeChunk.chunk_index)
Index("idx_knowledge_chunks_hash", KnowledgeChunk.content_hash)