"""
智能缓存管理服务
提供缓存预热、压缩、统计和优化策略
"""

import asyncio
import time
import json
import gzip
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from collections import defaultdict
from datetime import datetime, timedelta

from app.services.cache.cache_service import get_cache_service
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class CacheStats:
    """缓存统计信息"""
    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    size_bytes: int = 0
    last_reset: datetime = None
    
    @property
    def hit_rate(self) -> float:
        """缓存命中率"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    @property
    def total_operations(self) -> int:
        """总操作数"""
        return self.hits + self.misses + self.sets + self.deletes


class SmartCacheManager:
    """智能缓存管理器"""
    
    def __init__(self):
        self.cache = get_cache_service()
        self.stats: Dict[str, CacheStats] = defaultdict(CacheStats)
        self.compression_threshold = 1024  # 1KB以上启用压缩
        self.prefetch_tasks: Dict[str, asyncio.Task] = {}
        
    async def get_with_stats(self, key: str, category: str = "default") -> Any:
        """带统计的获取操作"""
        try:
            result = await self.cache.get(key)
            if result is not None:
                self.stats[category].hits += 1
                
                # 尝试解压缩
                if isinstance(result, bytes) and result.startswith(b'\x1f\x8b'):
                    result = gzip.decompress(result)
                    result = json.loads(result.decode('utf-8'))
                    
                return result
            else:
                self.stats[category].misses += 1
                return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            self.stats[category].misses += 1
            return None
    
    async def set_with_compression(
        self, 
        key: str, 
        value: Any, 
        expire: Optional[int] = None,
        category: str = "default",
        force_compression: bool = False
    ) -> bool:
        """带压缩的设置操作"""
        try:
            # 序列化数据
            if not isinstance(value, (str, bytes)):
                serialized = json.dumps(value, ensure_ascii=False).encode('utf-8')
            elif isinstance(value, str):
                serialized = value.encode('utf-8')
            else:
                serialized = value
            
            # 根据大小决定是否压缩
            if len(serialized) > self.compression_threshold or force_compression:
                compressed = gzip.compress(serialized)
                # 只有压缩效果显著时才使用
                if len(compressed) < len(serialized) * 0.8:
                    value_to_store = compressed
                    logger.debug(f"Compressed cache value for {key}: {len(serialized)} -> {len(compressed)} bytes")
                else:
                    value_to_store = serialized
            else:
                value_to_store = serialized
            
            result = await self.cache.set(key, value_to_store, expire)
            if result:
                self.stats[category].sets += 1
                self.stats[category].size_bytes += len(value_to_store)
            
            return result
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def get_or_compute(
        self,
        key: str,
        compute_func: callable,
        expire: Optional[int] = None,
        category: str = "default",
        **compute_kwargs
    ) -> Any:
        """获取缓存或计算值"""
        # 先尝试从缓存获取
        cached_value = await self.get_with_stats(key, category)
        if cached_value is not None:
            return cached_value
        
        # 计算新值
        try:
            computed_value = await compute_func(**compute_kwargs)
            
            # 缓存计算结果
            await self.set_with_compression(key, computed_value, expire, category)
            
            return computed_value
            
        except Exception as e:
            logger.error(f"Compute function failed for key {key}: {e}")
            raise
    
    async def prefetch_data(
        self, 
        prefetch_config: Dict[str, Any],
        category: str = "prefetch"
    ) -> Dict[str, bool]:
        """预取数据"""
        results = {}
        
        for key, config in prefetch_config.items():
            try:
                # 检查是否已经在缓存中
                if await self.cache.exists(key):
                    results[key] = True
                    continue
                
                # 获取预取函数和参数
                fetch_func = config.get('fetch_func')
                fetch_args = config.get('fetch_args', {})
                expire = config.get('expire', 3600)
                
                if fetch_func:
                    # 异步预取
                    task = asyncio.create_task(
                        self._prefetch_single(key, fetch_func, fetch_args, expire, category)
                    )
                    self.prefetch_tasks[key] = task
                    results[key] = True
                else:
                    results[key] = False
                    
            except Exception as e:
                logger.error(f"Prefetch failed for key {key}: {e}")
                results[key] = False
        
        return results
    
    async def _prefetch_single(
        self, 
        key: str, 
        fetch_func: callable, 
        fetch_args: dict,
        expire: int,
        category: str
    ):
        """单个预取任务"""
        try:
            data = await fetch_func(**fetch_args)
            await self.set_with_compression(key, data, expire, category)
            logger.info(f"Prefetched data for key: {key}")
        except Exception as e:
            logger.error(f"Prefetch task failed for key {key}: {e}")
        finally:
            # 清理完成的任务
            self.prefetch_tasks.pop(key, None)
    
    async def batch_get(self, keys: List[str], category: str = "batch") -> Dict[str, Any]:
        """批量获取"""
        results = {}
        tasks = []
        
        for key in keys:
            task = asyncio.create_task(self.get_with_stats(key, category))
            tasks.append((key, task))
        
        for key, task in tasks:
            try:
                result = await task
                results[key] = result
            except Exception as e:
                logger.error(f"Batch get failed for key {key}: {e}")
                results[key] = None
        
        return results
    
    async def batch_set(
        self, 
        data: Dict[str, Any], 
        expire: Optional[int] = None,
        category: str = "batch"
    ) -> Dict[str, bool]:
        """批量设置"""
        results = {}
        tasks = []
        
        for key, value in data.items():
            task = asyncio.create_task(
                self.set_with_compression(key, value, expire, category)
            )
            tasks.append((key, task))
        
        for key, task in tasks:
            try:
                result = await task
                results[key] = result
            except Exception as e:
                logger.error(f"Batch set failed for key {key}: {e}")
                results[key] = False
        
        return results
    
    async def get_cache_stats(self) -> Dict[str, Dict]:
        """获取缓存统计信息"""
        stats_data = {}
        
        for category, stats in self.stats.items():
            stats_data[category] = {
                "hits": stats.hits,
                "misses": stats.misses,
                "sets": stats.sets,
                "deletes": stats.deletes,
                "hit_rate": stats.hit_rate,
                "total_operations": stats.total_operations,
                "size_bytes": stats.size_bytes,
                "last_reset": stats.last_reset.isoformat() if stats.last_reset else None
            }
        
        # 添加Redis信息
        try:
            redis_info = await self.cache.get_redis_info()
            stats_data["redis_info"] = redis_info
        except Exception as e:
            logger.warning(f"Failed to get Redis info: {e}")
        
        return stats_data
    
    async def optimize_cache(self) -> Dict[str, Any]:
        """缓存优化操作"""
        optimization_results = {
            "expired_keys_cleaned": 0,
            "memory_freed_bytes": 0,
            "optimization_time": 0,
            "recommendations": []
        }
        
        start_time = time.time()
        
        try:
            # 清理过期键
            expired_count = await self.cache.cleanup_expired()
            optimization_results["expired_keys_cleaned"] = expired_count
            
            # 分析缓存使用模式
            stats = await self.get_cache_stats()
            
            recommendations = []
            for category, stat in stats.items():
                if isinstance(stat, dict) and "hit_rate" in stat:
                    hit_rate = stat["hit_rate"]
                    if hit_rate < 0.6:
                        recommendations.append(
                            f"Category '{category}' has low hit rate ({hit_rate:.2%}), "
                            f"consider adjusting cache strategy"
                        )
                    elif hit_rate > 0.95:
                        recommendations.append(
                            f"Category '{category}' has very high hit rate ({hit_rate:.2%}), "
                            f"consider increasing expire time"
                        )
            
            optimization_results["recommendations"] = recommendations
            
        except Exception as e:
            logger.error(f"Cache optimization failed: {e}")
        
        optimization_results["optimization_time"] = time.time() - start_time
        return optimization_results
    
    async def warm_up_cache(self, warmup_config: Dict[str, Any]) -> Dict[str, bool]:
        """缓存预热"""
        logger.info("Starting cache warm-up...")
        
        # 常用数据预热配置
        default_warmup = {
            "user_profiles": {
                "fetch_func": self._warmup_user_profiles,
                "expire": 1800
            },
            "system_config": {
                "fetch_func": self._warmup_system_config,
                "expire": 3600
            },
            "knowledge_index": {
                "fetch_func": self._warmup_knowledge_index,
                "expire": 3600
            }
        }
        
        # 合并用户配置
        warmup_config = {**default_warmup, **warmup_config}
        
        results = await self.prefetch_data(warmup_config, "warmup")
        
        logger.info(f"Cache warm-up completed: {sum(results.values())}/{len(results)} successful")
        return results
    
    async def _warmup_user_profiles(self) -> List[Dict]:
        """预热用户配置数据"""
        try:
            # 这里应该从数据库获取活跃用户列表
            # 简化实现，返回空列表
            return []
        except Exception as e:
            logger.error(f"User profiles warmup failed: {e}")
            return []
    
    async def _warmup_system_config(self) -> Dict:
        """预热系统配置"""
        try:
            # 这里应该从数据库获取系统配置
            return {
                "version": "1.0.0",
                "features": ["diagnosis", "knowledge", "execution"],
                "limits": {"max_upload_size": 10485760}
            }
        except Exception as e:
            logger.error(f"System config warmup failed: {e}")
            return {}
    
    async def _warmup_knowledge_index(self) -> Dict:
        """预热知识库索引"""
        try:
            # 这里应该预加载知识库索引
            return {"total_documents": 0, "categories": []}
        except Exception as e:
            logger.error(f"Knowledge index warmup failed: {e}")
            return {}
    
    def reset_stats(self, category: Optional[str] = None):
        """重置统计信息"""
        if category:
            if category in self.stats:
                self.stats[category] = CacheStats()
                self.stats[category].last_reset = datetime.now()
        else:
            self.stats.clear()


# 全局智能缓存管理器实例
_smart_cache_manager: Optional[SmartCacheManager] = None


def get_smart_cache_manager() -> SmartCacheManager:
    """获取智能缓存管理器实例"""
    global _smart_cache_manager
    if _smart_cache_manager is None:
        _smart_cache_manager = SmartCacheManager()
    return _smart_cache_manager


# 便捷函数
async def cache_with_compression(
    key: str, 
    value: Any, 
    expire: Optional[int] = None,
    category: str = "default"
) -> bool:
    """压缩缓存便捷函数"""
    manager = get_smart_cache_manager()
    return await manager.set_with_compression(key, value, expire, category)


async def get_or_cache(
    key: str,
    compute_func: callable,
    expire: Optional[int] = None,
    category: str = "default",
    **kwargs
) -> Any:
    """获取或缓存便捷函数"""
    manager = get_smart_cache_manager()
    return await manager.get_or_compute(key, compute_func, expire, category, **kwargs)