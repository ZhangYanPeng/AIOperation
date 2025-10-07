"""
缓存装饰器
提供方便的缓存功能
"""
import hashlib
import functools
from typing import Any, Callable, Optional, Union
from datetime import timedelta
from app.services.cache.cache_service import get_cache_service
from app.core.logging import get_logger

logger = get_logger(__name__)


def cache_result(
    key_prefix: str,
    expire: Optional[Union[int, timedelta]] = None,
    key_generator: Optional[Callable] = None
):
    """
    缓存函数结果装饰器
    
    Args:
        key_prefix: 缓存键前缀
        expire: 过期时间
        key_generator: 自定义键生成函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache_service()
            
            # 生成缓存键
            if key_generator:
                cache_key = key_generator(*args, **kwargs)
            else:
                # 默认键生成逻辑
                key_data = f"{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
                key_hash = hashlib.md5(key_data.encode()).hexdigest()
                cache_key = f"{key_prefix}:{key_hash}"
            
            # 尝试从缓存获取结果
            cached_result = await cache.get(cache_key)
            if cached_result is not None:
                logger.debug("Cache hit", key=cache_key, function=func.__name__)
                return cached_result
            
            # 执行函数
            result = await func(*args, **kwargs)
            
            # 缓存结果
            await cache.set(cache_key, result, expire)
            logger.debug("Cache set", key=cache_key, function=func.__name__)
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(pattern: str):
    """
    缓存失效装饰器
    在函数执行后清除匹配模式的缓存
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            # 清除缓存
            cache = get_cache_service()
            cleared_count = await cache.clear_pattern(pattern)
            logger.debug("Cache invalidated", pattern=pattern, count=cleared_count)
            
            return result
        
        return wrapper
    return decorator


# 会话缓存相关
class SessionCache:
    """会话缓存管理"""
    
    def __init__(self):
        self.cache = get_cache_service()
        self.prefix = "session"
    
    async def get_session_data(self, session_id: str) -> Optional[dict]:
        """获取会话数据"""
        key = f"{self.prefix}:{session_id}"
        return await self.cache.get(key)
    
    async def set_session_data(
        self, 
        session_id: str, 
        data: dict, 
        expire: int = 3600
    ) -> bool:
        """设置会话数据"""
        key = f"{self.prefix}:{session_id}"
        return await self.cache.set(key, data, expire)
    
    async def update_session_data(self, session_id: str, updates: dict) -> bool:
        """更新会话数据"""
        key = f"{self.prefix}:{session_id}"
        session_data = await self.cache.get(key, {})
        session_data.update(updates)
        return await self.cache.set(key, session_data)
    
    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        key = f"{self.prefix}:{session_id}"
        return await self.cache.delete(key)


# 用户缓存相关
class UserCache:
    """用户缓存管理"""
    
    def __init__(self):
        self.cache = get_cache_service()
        self.prefix = "user"
    
    async def get_user_data(self, user_id: str) -> Optional[dict]:
        """获取用户数据"""
        key = f"{self.prefix}:{user_id}"
        return await self.cache.get(key)
    
    async def set_user_data(
        self, 
        user_id: str, 
        data: dict, 
        expire: int = 1800
    ) -> bool:
        """设置用户数据"""
        key = f"{self.prefix}:{user_id}"
        return await self.cache.set(key, data, expire)
    
    async def delete_user_cache(self, user_id: str) -> bool:
        """删除用户缓存"""
        pattern = f"{self.prefix}:{user_id}*"
        return await self.cache.clear_pattern(pattern) > 0


# 限流缓存
class RateLimitCache:
    """限流缓存管理"""
    
    def __init__(self):
        self.cache = get_cache_service()
        self.prefix = "ratelimit"
    
    async def is_rate_limited(
        self, 
        identifier: str, 
        limit: int, 
        window: int
    ) -> tuple[bool, int]:
        """
        检查是否触发限流
        
        Returns:
            (is_limited, remaining_requests)
        """
        key = f"{self.prefix}:{identifier}"
        
        # 获取当前计数
        current_count = await self.cache.get(key, 0)
        
        if current_count >= limit:
            return True, 0
        
        # 增加计数
        new_count = await self.cache.incr(key)
        
        # 设置过期时间（仅在第一次设置时）
        if new_count == 1:
            await self.cache.expire(key, window)
        
        remaining = max(0, limit - new_count)
        return False, remaining
    
    async def reset_rate_limit(self, identifier: str) -> bool:
        """重置限流计数"""
        key = f"{self.prefix}:{identifier}"
        return await self.cache.delete(key)


# 知识库缓存
class KnowledgeCache:
    """知识库缓存管理"""
    
    def __init__(self):
        self.cache = get_cache_service()
        self.prefix = "knowledge"
    
    async def get_search_result(self, query_hash: str) -> Optional[list]:
        """获取搜索结果缓存"""
        key = f"{self.prefix}:search:{query_hash}"
        return await self.cache.get(key)
    
    async def set_search_result(
        self, 
        query_hash: str, 
        results: list, 
        expire: int = 86400
    ) -> bool:
        """设置搜索结果缓存"""
        key = f"{self.prefix}:search:{query_hash}"
        return await self.cache.set(key, results, expire)
    
    async def get_document_cache(self, document_id: str) -> Optional[dict]:
        """获取文档缓存"""
        key = f"{self.prefix}:doc:{document_id}"
        return await self.cache.get(key)
    
    async def set_document_cache(
        self, 
        document_id: str, 
        document_data: dict, 
        expire: int = 3600
    ) -> bool:
        """设置文档缓存"""
        key = f"{self.prefix}:doc:{document_id}"
        return await self.cache.set(key, document_data, expire)
    
    async def invalidate_document_cache(self, document_id: str) -> bool:
        """失效文档相关缓存"""
        pattern = f"{self.prefix}:*:{document_id}*"
        return await self.cache.clear_pattern(pattern) > 0


# 全局缓存管理器实例 - 在实际使用时才初始化
_session_cache: Optional[SessionCache] = None
_user_cache: Optional[UserCache] = None
_rate_limit_cache: Optional[RateLimitCache] = None
_knowledge_cache: Optional[KnowledgeCache] = None


def get_session_cache() -> SessionCache:
    """获取会话缓存实例"""
    global _session_cache
    if _session_cache is None:
        _session_cache = SessionCache()
    return _session_cache


def get_user_cache() -> UserCache:
    """获取用户缓存实例"""
    global _user_cache
    if _user_cache is None:
        _user_cache = UserCache()
    return _user_cache


def get_rate_limit_cache() -> RateLimitCache:
    """获取限流缓存实例"""
    global _rate_limit_cache
    if _rate_limit_cache is None:
        _rate_limit_cache = RateLimitCache()
    return _rate_limit_cache


def get_knowledge_cache() -> KnowledgeCache:
    """获取知识库缓存实例"""
    global _knowledge_cache
    if _knowledge_cache is None:
        _knowledge_cache = KnowledgeCache()
    return _knowledge_cache


# 为了向后兼容，提供全局变量接口
def _lazy_init():
    """延迟初始化全局实例"""
    global session_cache, user_cache, rate_limit_cache, knowledge_cache
    if 'session_cache' not in globals():
        session_cache = get_session_cache()
    if 'user_cache' not in globals():
        user_cache = get_user_cache()
    if 'rate_limit_cache' not in globals():
        rate_limit_cache = get_rate_limit_cache()
    if 'knowledge_cache' not in globals():
        knowledge_cache = get_knowledge_cache()

# 立即初始化全局变量
_lazy_init()