"""
缓存服务类
提供统一的缓存接口
"""
import json
import pickle
from typing import Any, Optional, Union, Dict, List
from datetime import timedelta
import redis.asyncio as redis
from app.services.cache.redis_client import get_redis
from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheService:
    """缓存服务类"""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis = redis_client or get_redis()
    
    async def get(self, key: str, default: Any = None) -> Any:
        """获取缓存值"""
        try:
            value = await self.redis.get(key)
            if value is None:
                return default
            
            # 尝试JSON解析
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                # 如果不是JSON，尝试pickle
                try:
                    return pickle.loads(value)
                except (pickle.PickleError, TypeError):
                    # 返回原始字符串
                    return value
        except Exception as e:
            logger.error("Cache get error", key=key, error=str(e))
            return default
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        expire: Optional[Union[int, timedelta]] = None
    ) -> bool:
        """设置缓存值"""
        try:
            # 序列化值
            if isinstance(value, (dict, list, tuple)):
                serialized_value = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, (str, int, float, bool)):
                serialized_value = json.dumps(value)
            else:
                # 复杂对象使用pickle
                serialized_value = pickle.dumps(value)
            
            # 设置过期时间
            if isinstance(expire, timedelta):
                expire = int(expire.total_seconds())
            
            result = await self.redis.set(key, serialized_value, ex=expire)
            return bool(result)
        except Exception as e:
            logger.error("Cache set error", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            result = await self.redis.delete(key)
            return bool(result)
        except Exception as e:
            logger.error("Cache delete error", key=key, error=str(e))
            return False
    
    async def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        try:
            result = await self.redis.exists(key)
            return bool(result)
        except Exception as e:
            logger.error("Cache exists error", key=key, error=str(e))
            return False
    
    async def expire(self, key: str, seconds: int) -> bool:
        """设置缓存过期时间"""
        try:
            result = await self.redis.expire(key, seconds)
            return bool(result)
        except Exception as e:
            logger.error("Cache expire error", key=key, error=str(e))
            return False
    
    async def ttl(self, key: str) -> int:
        """获取缓存剩余时间"""
        try:
            return await self.redis.ttl(key)
        except Exception as e:
            logger.error("Cache ttl error", key=key, error=str(e))
            return -1
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """递增计数器"""
        try:
            return await self.redis.incr(key, amount)
        except Exception as e:
            logger.error("Cache incr error", key=key, error=str(e))
            return 0
    
    async def decr(self, key: str, amount: int = 1) -> int:
        """递减计数器"""
        try:
            return await self.redis.decr(key, amount)
        except Exception as e:
            logger.error("Cache decr error", key=key, error=str(e))
            return 0
    
    async def hget(self, name: str, key: str, default: Any = None) -> Any:
        """获取哈希字段值"""
        try:
            value = await self.redis.hget(name, key)
            if value is None:
                return default
            
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error("Cache hget error", name=name, key=key, error=str(e))
            return default
    
    async def hset(self, name: str, key: str, value: Any) -> bool:
        """设置哈希字段值"""
        try:
            if isinstance(value, (dict, list, tuple)):
                serialized_value = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, (str, int, float, bool)):
                serialized_value = json.dumps(value)
            else:
                serialized_value = str(value)
            
            result = await self.redis.hset(name, key, serialized_value)
            return bool(result)
        except Exception as e:
            logger.error("Cache hset error", name=name, key=key, error=str(e))
            return False
    
    async def hgetall(self, name: str) -> Dict[str, Any]:
        """获取所有哈希字段"""
        try:
            result = await self.redis.hgetall(name)
            parsed_result = {}
            for key, value in result.items():
                try:
                    parsed_result[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    parsed_result[key] = value
            return parsed_result
        except Exception as e:
            logger.error("Cache hgetall error", name=name, error=str(e))
            return {}
    
    async def hdel(self, name: str, *keys: str) -> int:
        """删除哈希字段"""
        try:
            return await self.redis.hdel(name, *keys)
        except Exception as e:
            logger.error("Cache hdel error", name=name, keys=keys, error=str(e))
            return 0
    
    async def lpush(self, name: str, *values: Any) -> int:
        """向列表左侧推入元素"""
        try:
            serialized_values = []
            for value in values:
                if isinstance(value, (dict, list, tuple)):
                    serialized_values.append(json.dumps(value, ensure_ascii=False))
                else:
                    serialized_values.append(str(value))
            
            return await self.redis.lpush(name, *serialized_values)
        except Exception as e:
            logger.error("Cache lpush error", name=name, error=str(e))
            return 0
    
    async def rpop(self, name: str, default: Any = None) -> Any:
        """从列表右侧弹出元素"""
        try:
            value = await self.redis.rpop(name)
            if value is None:
                return default
            
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error("Cache rpop error", name=name, error=str(e))
            return default
    
    async def llen(self, name: str) -> int:
        """获取列表长度"""
        try:
            return await self.redis.llen(name)
        except Exception as e:
            logger.error("Cache llen error", name=name, error=str(e))
            return 0
    
    async def clear_pattern(self, pattern: str) -> int:
        """清除匹配模式的缓存"""
        try:
            keys = await self.redis.keys(pattern)
            if keys:
                return await self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error("Cache clear_pattern error", pattern=pattern, error=str(e))
            return 0


# 全局缓存服务实例
cache_service: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """获取缓存服务实例"""
    global cache_service
    if cache_service is None:
        cache_service = CacheService()
    return cache_service