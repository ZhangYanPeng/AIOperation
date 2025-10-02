"""
数据库基础模型
定义所有表的基类和公共字段
"""
import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import Column, String, DateTime, Boolean, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.sql import func


@as_declarative()
class Base:
    """所有数据库模型的基类"""
    id: Any
    __name__: str
    
    # 为所有表生成表名
    @declared_attr
    def __tablename__(cls) -> str:
        return cls.__name__.lower()


class TimestampMixin:
    """时间戳混合类"""
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间"
    )


class SoftDeleteMixin:
    """软删除混合类"""
    deleted_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="删除时间"
    )
    is_deleted = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否已删除"
    )


class UUIDMixin:
    """UUID主键混合类"""
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="主键ID"
    )


class BaseModel(Base, UUIDMixin, TimestampMixin):
    """基础模型类"""
    __abstract__ = True


class BaseModelWithSoftDelete(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """带软删除的基础模型类"""
    __abstract__ = True