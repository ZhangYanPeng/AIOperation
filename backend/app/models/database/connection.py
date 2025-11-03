"""
数据库连接管理
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ⚠️ 禁用数据库引擎创建，系统使用 Elasticsearch 作为主存储
# 创建异步数据库引擎
engine = None
try:
    engine = create_async_engine(
        settings.database_url,
        pool_size=settings.database.pool_size,
        max_overflow=settings.database.max_overflow,
        echo=settings.database.echo,
        poolclass=NullPool if "sqlite" in settings.database_url else None,
        future=True,
    )
except Exception as e:
    logger.warning(f"⚠️ 数据库引擎创建失败，系统将使用 Elasticsearch: {e}")
    engine = None

# 创建会话工厂
AsyncSessionLocal = None
if engine:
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
    if not AsyncSessionLocal:
        logger.error("数据库未初始化")
        raise RuntimeError("数据库未初始化")
        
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
    if not engine:
        logger.warning("⚠️ 数据库引擎未初始化，跳过数据库表创建")
        return
        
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
        logger.info("Database initialized successfully")
    except Exception as e:
        # 如果是类型已存在的错误，忽略它
        if "already exists" in str(e) or "duplicate key" in str(e):
            logger.warning(f"Database objects already exist, continuing: {e}")
        else:
            # ⚠️ 数据库连接失败不阻塞应用启动（系统使用 Elasticsearch 作为主存储）
            logger.warning(f"❌ Database initialization failed: {e}")
            logger.warning("Database initialization failed: {e}")
            logger.warning("⚠️ 系统将继续启动，使用 Elasticsearch 作为主存储引擎")
            # 不再抛出异常，允许应用继续启动
            return


async def close_db() -> None:
    """关闭数据库连接"""
    if not engine:
        logger.info("数据库引擎未初始化，无需关闭")
        return
        
    logger.info("Closing database connections...")
    await engine.dispose()
    logger.info("Database connections closed")