"""
数据库连接管理
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# 创建异步数据库引擎
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
    echo=settings.database.echo,
    poolclass=NullPool if "sqlite" in settings.database_url else None,
    future=True,
)

# 创建会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话
    用作FastAPI依赖项
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error("Database session error", error=str(e))
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """初始化数据库"""
    from app.models.database.base import Base
    from app.models.database.user import User
    from app.models.database.diagnosis import DiagnosisSession, SessionMessage
    from app.models.database.execution import ExecutionStep, ExecutionTask
    from app.models.database.knowledge import KnowledgeDocument, KnowledgeChunk
    
    logger.info("Initializing database...")
    
    try:
        async with engine.begin() as conn:
            # 创建所有表
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        # 如果是类型已存在的错误，忽略它
        if "already exists" in str(e) or "duplicate key" in str(e):
            logger.warning(f"Database objects already exist, continuing: {e}")
        else:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    logger.info("Database initialized successfully")


async def close_db() -> None:
    """关闭数据库连接"""
    logger.info("Closing database connections...")
    await engine.dispose()
    logger.info("Database connections closed")