"""
用户相关数据模型
"""
from sqlalchemy import Column, String, Boolean, JSON, Index
from sqlalchemy.orm import relationship
from app.models.database.base import BaseModelWithSoftDelete


class User(BaseModelWithSoftDelete):
    """用户表"""
    __tablename__ = "users"
    
    username = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="用户名"
    )
    email = Column(
        String(100),
        unique=True,
        nullable=True,
        index=True,
        comment="邮箱"
    )
    password_hash = Column(
        String(255),
        nullable=False,
        comment="密码哈希"
    )
    full_name = Column(
        String(100),
        nullable=True,
        comment="全名"
    )
    role = Column(
        String(20),
        nullable=False,
        default="user",
        comment="用户角色: admin, user, readonly"
    )
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="是否激活"
    )
    permissions = Column(
        JSON,
        nullable=True,
        comment="用户权限配置"
    )
    last_login_at = Column(
        String(50),
        nullable=True,
        comment="最后登录时间"
    )
    login_count = Column(
        String(20),
        default="0",
        nullable=False,
        comment="登录次数"
    )
    
    # 关联关系
    diagnosis_sessions = relationship(
        "DiagnosisSession",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<User(username='{self.username}', role='{self.role}')>"


# 索引定义
Index("idx_users_username_active", User.username, User.is_active)
Index("idx_users_role_active", User.role, User.is_active)