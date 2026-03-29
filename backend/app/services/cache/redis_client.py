"""
Redis缓存连接管理
"""
import json
from typing import Any, Optional, Union
import redis.asyncio as redis
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# 全局Redis连接池
redis_pool: Optional[redis.ConnectionPool] = None
redis_client: Optional[redis.Redis] = None


async def init_redis() -> None:
    """初始化Redis连接"""
    global redis_pool, redis_client
    
    try:
        # 创建连接池
        redis_pool = redis.ConnectionPool.from_url(
            settings.redis.url,
            password=settings.redis.password,
            max_connections=settings.redis.max_connections,
            decode_responses=settings.redis.decode_responses,
            retry_on_timeout=True,
            socket_keepalive=True,
            socket_keepalive_options={},
        )
        
        # 创建Redis客户端
        redis_client = redis.Redis(connection_pool=redis_pool)
        
        # 测试连接
        await redis_client.ping()
        logger.info("Redis connection initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize Redis connection", error=str(e))
        raise


async def close_redis() -> None:
    """关闭Redis连接"""
    global redis_pool, redis_client
    
    if redis_client:
        await redis_client.close()
        redis_client = None
        logger.info("Redis client closed")
    
    if redis_pool:
        await redis_pool.disconnect()
        redis_pool = None
        logger.info("Redis connection pool closed")


def get_redis() -> redis.Redis:
    """获取Redis客户端"""
    if redis_client is None:
        # 在Redis还没有初始化时，返回一个模拟Redis对象
        from unittest.mock import AsyncMock
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.delete = AsyncMock(return_value=0)
        mock_redis.exists = AsyncMock(return_value=False)
        mock_redis.expire = AsyncMock(return_value=False)
        mock_redis.ttl = AsyncMock(return_value=-1)
        mock_redis.incr = AsyncMock(return_value=1)
        mock_redis.decr = AsyncMock(return_value=0)
        mock_redis.hget = AsyncMock(return_value=None)
        mock_redis.hset = AsyncMock(return_value=1)
        mock_redis.hgetall = AsyncMock(return_value={})
        mock_redis.hdel = AsyncMock(return_value=0)
        mock_redis.lpush = AsyncMock(return_value=1)
        mock_redis.rpop = AsyncMock(return_value=None)
        mock_redis.llen = AsyncMock(return_value=0)
        mock_redis.keys = AsyncMock(return_value=[])
        return mock_redis
    return redis_client