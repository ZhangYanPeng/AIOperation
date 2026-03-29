"""
分层存储架构
实现内存-Redis-PostgreSQL-文件系统的多层次数据存储
"""
import asyncio
import json
import time
import pickle
import hashlib
import os
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from abc import ABC, abstractmethod
import redis.asyncio as redis
import asyncpg
from pathlib import Path

from app.services.session.session_request import Session, SessionRequest
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class StorageLayer(str, Enum):
    """存储层级"""
    MEMORY = "memory"        # 内存层
    REDIS = "redis"          # Redis缓存层
    DATABASE = "database"    # PostgreSQL数据库层
    FILESYSTEM = "filesystem" # 文件系统层


class DataType(str, Enum):
    """数据类型"""
    SESSION = "session"
    CONTEXT = "context"
    HISTORY = "history"
    METRICS = "metrics"
    CACHE = "cache"
    BLOB = "blob"


@dataclass
class StorageMetadata:
    """存储元数据"""
    key: str
    data_type: DataType
    layer: StorageLayer
    size_bytes: int
    created_at: float
    updated_at: float
    access_count: int = 0
    last_access: float = 0
    ttl: Optional[int] = None  # 生存时间（秒）
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.last_access == 0:
            self.last_access = self.created_at


class StorageBackend(ABC):
    """存储后端抽象接口"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """获取数据"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置数据"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """删除数据"""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass
    
    @abstractmethod
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """列出键"""
        pass
    
    @abstractmethod
    async def get_size(self, key: str) -> Optional[int]:
        """获取数据大小"""
        pass


class MemoryStorage(StorageBackend):
    """内存存储后端"""
    
    def __init__(self, max_size: int = 1000):
        self.data: Dict[str, Any] = {}
        self.metadata: Dict[str, StorageMetadata] = {}
        self.max_size = max_size
        self.access_order: List[str] = []  # LRU访问顺序
    
    async def get(self, key: str) -> Optional[Any]:
        if key in self.data:
            # 更新访问信息
            self._update_access(key)
            return self.data[key]
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            # 检查容量
            if len(self.data) >= self.max_size and key not in self.data:
                await self._evict_lru()
            
            # 存储数据
            self.data[key] = value
            
            # 更新元数据
            size_bytes = len(pickle.dumps(value))
            current_time = time.time()
            
            if key in self.metadata:
                metadata = self.metadata[key]
                metadata.updated_at = current_time
                metadata.size_bytes = size_bytes
                if ttl:
                    metadata.ttl = ttl
            else:
                metadata = StorageMetadata(
                    key=key,
                    data_type=DataType.CACHE,
                    layer=StorageLayer.MEMORY,
                    size_bytes=size_bytes,
                    created_at=current_time,
                    updated_at=current_time,
                    ttl=ttl
                )
                self.metadata[key] = metadata
            
            self._update_access(key)
            return True
            
        except Exception as e:
            logger.error(f"Memory storage set failed: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        if key in self.data:
            del self.data[key]
            del self.metadata[key]
            if key in self.access_order:
                self.access_order.remove(key)
            return True
        return False
    
    async def exists(self, key: str) -> bool:
        return key in self.data
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        import fnmatch
        return [key for key in self.data.keys() if fnmatch.fnmatch(key, pattern)]
    
    async def get_size(self, key: str) -> Optional[int]:
        if key in self.metadata:
            return self.metadata[key].size_bytes
        return None
    
    def _update_access(self, key: str):
        """更新访问信息"""
        current_time = time.time()
        if key in self.metadata:
            self.metadata[key].access_count += 1
            self.metadata[key].last_access = current_time
        
        # 更新LRU顺序
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
    
    async def _evict_lru(self):
        """LRU淘汰"""
        if self.access_order:
            key_to_evict = self.access_order[0]
            await self.delete(key_to_evict)
            logger.debug(f"Evicted key from memory: {key_to_evict}")


class RedisStorage(StorageBackend):
    """Redis存储后端"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis_url = redis_url
        self.redis_client = None
    
    async def _get_client(self):
        """获取Redis客户端"""
        if self.redis_client is None:
            self.redis_client = await redis.from_url(self.redis_url)
        return self.redis_client
    
    async def get(self, key: str) -> Optional[Any]:
        try:
            client = await self._get_client()
            data = await client.get(key)
            if data:
                return pickle.loads(data)
            return None
        except Exception as e:
            logger.error(f"Redis get failed: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            client = await self._get_client()
            data = pickle.dumps(value)
            
            if ttl:
                await client.setex(key, ttl, data)
            else:
                await client.set(key, data)
            
            return True
        except Exception as e:
            logger.error(f"Redis set failed: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        try:
            client = await self._get_client()
            result = await client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Redis delete failed: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        try:
            client = await self._get_client()
            result = await client.exists(key)
            return result > 0
        except Exception as e:
            logger.error(f"Redis exists failed: {e}")
            return False
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        try:
            client = await self._get_client()
            keys = await client.keys(pattern)
            return [key.decode() for key in keys]
        except Exception as e:
            logger.error(f"Redis list_keys failed: {e}")
            return []
    
    async def get_size(self, key: str) -> Optional[int]:
        try:
            client = await self._get_client()
            size = await client.memory_usage(key)
            return size
        except Exception as e:
            logger.debug(f"Redis get_size failed: {e}")
            return None


class DatabaseStorage(StorageBackend):
    """PostgreSQL数据库存储后端"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool = None
    
    async def _get_pool(self):
        """获取连接池"""
        if self.pool is None:
            self.pool = await asyncpg.create_pool(self.database_url)
        return self.pool
    
    async def get(self, key: str) -> Optional[Any]:
        try:
            pool = await self._get_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT data FROM storage_data WHERE key = $1", key
                )
                if row:
                    return pickle.loads(row['data'])
                return None
        except Exception as e:
            logger.error(f"Database get failed: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            pool = await self._get_pool()
            data = pickle.dumps(value)
            size_bytes = len(data)
            current_time = time.time()
            expires_at = current_time + ttl if ttl else None
            
            async with pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO storage_data (key, data, size_bytes, created_at, updated_at, expires_at)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    ON CONFLICT (key) DO UPDATE SET
                        data = EXCLUDED.data,
                        size_bytes = EXCLUDED.size_bytes,
                        updated_at = EXCLUDED.updated_at,
                        expires_at = EXCLUDED.expires_at
                """, key, data, size_bytes, current_time, current_time, expires_at)
            
            return True
        except Exception as e:
            logger.error(f"Database set failed: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        try:
            pool = await self._get_pool()
            async with pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM storage_data WHERE key = $1", key
                )
                return result.split()[-1] != '0'
        except Exception as e:
            logger.error(f"Database delete failed: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        try:
            pool = await self._get_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT 1 FROM storage_data WHERE key = $1", key
                )
                return row is not None
        except Exception as e:
            logger.error(f"Database exists failed: {e}")
            return False
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        try:
            pool = await self._get_pool()
            async with pool.acquire() as conn:
                # 转换通配符模式为SQL LIKE模式
                sql_pattern = pattern.replace('*', '%').replace('?', '_')
                rows = await conn.fetch(
                    "SELECT key FROM storage_data WHERE key LIKE $1", sql_pattern
                )
                return [row['key'] for row in rows]
        except Exception as e:
            logger.error(f"Database list_keys failed: {e}")
            return []
    
    async def get_size(self, key: str) -> Optional[int]:
        try:
            pool = await self._get_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT size_bytes FROM storage_data WHERE key = $1", key
                )
                if row:
                    return row['size_bytes']
                return None
        except Exception as e:
            logger.error(f"Database get_size failed: {e}")
            return None
    
    async def cleanup_expired(self):
        """清理过期数据"""
        try:
            pool = await self._get_pool()
            current_time = time.time()
            async with pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM storage_data WHERE expires_at IS NOT NULL AND expires_at < $1",
                    current_time
                )
                deleted_count = int(result.split()[-1])
                if deleted_count > 0:
                    logger.info(f"Cleaned up {deleted_count} expired database records")
        except Exception as e:
            logger.error(f"Database cleanup failed: {e}")


class FileSystemStorage(StorageBackend):
    """文件系统存储后端"""
    
    def __init__(self, base_path: str = "./storage"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def _get_file_path(self, key: str) -> Path:
        """获取文件路径"""
        # 使用哈希来避免文件名冲突和路径问题
        hash_name = hashlib.md5(key.encode()).hexdigest()
        return self.base_path / f"{hash_name}.pkl"
    
    def _get_metadata_path(self, key: str) -> Path:
        """获取元数据文件路径"""
        hash_name = hashlib.md5(key.encode()).hexdigest()
        return self.base_path / f"{hash_name}.meta"
    
    async def get(self, key: str) -> Optional[Any]:
        try:
            file_path = self._get_file_path(key)
            if file_path.exists():
                with open(file_path, 'rb') as f:
                    return pickle.load(f)
            return None
        except Exception as e:
            logger.error(f"FileSystem get failed: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            file_path = self._get_file_path(key)
            metadata_path = self._get_metadata_path(key)
            
            # 写入数据
            with open(file_path, 'wb') as f:
                pickle.dump(value, f)
            
            # 写入元数据
            size_bytes = file_path.stat().st_size
            current_time = time.time()
            expires_at = current_time + ttl if ttl else None
            
            metadata = {
                'key': key,
                'size_bytes': size_bytes,
                'created_at': current_time,
                'updated_at': current_time,
                'expires_at': expires_at
            }
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f)
            
            return True
        except Exception as e:
            logger.error(f"FileSystem set failed: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        try:
            file_path = self._get_file_path(key)
            metadata_path = self._get_metadata_path(key)
            
            deleted = False
            if file_path.exists():
                file_path.unlink()
                deleted = True
            
            if metadata_path.exists():
                metadata_path.unlink()
            
            return deleted
        except Exception as e:
            logger.error(f"FileSystem delete failed: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        file_path = self._get_file_path(key)
        return file_path.exists()
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        try:
            import fnmatch
            keys = []
            
            for metadata_file in self.base_path.glob("*.meta"):
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                        key = metadata.get('key', '')
                        if fnmatch.fnmatch(key, pattern):
                            keys.append(key)
                except:
                    continue
            
            return keys
        except Exception as e:
            logger.error(f"FileSystem list_keys failed: {e}")
            return []
    
    async def get_size(self, key: str) -> Optional[int]:
        try:
            metadata_path = self._get_metadata_path(key)
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    return metadata.get('size_bytes')
            return None
        except Exception as e:
            logger.error(f"FileSystem get_size failed: {e}")
            return None
    
    async def cleanup_expired(self):
        """清理过期文件"""
        try:
            current_time = time.time()
            cleaned_count = 0
            
            for metadata_file in self.base_path.glob("*.meta"):
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                    
                    expires_at = metadata.get('expires_at')
                    if expires_at and current_time > expires_at:
                        key = metadata.get('key', '')
                        if await self.delete(key):
                            cleaned_count += 1
                except:
                    continue
            
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} expired files")
        except Exception as e:
            logger.error(f"FileSystem cleanup failed: {e}")


class LayeredStorageManager:
    """分层存储管理器"""
    
    def __init__(
        self,
        memory_size: int = 1000,
        redis_url: str = "redis://localhost:6379/0",
        database_url: str = "postgresql://user:pass@localhost/db",
        filesystem_path: str = "./storage"
    ):
        # 初始化各层存储
        self.memory = MemoryStorage(memory_size)
        self.redis = RedisStorage(redis_url)
        self.database = DatabaseStorage(database_url)
        self.filesystem = FileSystemStorage(filesystem_path)
        
        # 存储层映射
        self.layers = {
            StorageLayer.MEMORY: self.memory,
            StorageLayer.REDIS: self.redis,
            StorageLayer.DATABASE: self.database,
            StorageLayer.FILESYSTEM: self.filesystem
        }
        
        # 数据类型到存储层的映射策略
        self.storage_strategy = {
            DataType.SESSION: [StorageLayer.MEMORY, StorageLayer.REDIS, StorageLayer.DATABASE],
            DataType.CONTEXT: [StorageLayer.MEMORY, StorageLayer.REDIS],
            DataType.HISTORY: [StorageLayer.DATABASE, StorageLayer.FILESYSTEM],
            DataType.METRICS: [StorageLayer.REDIS, StorageLayer.DATABASE],
            DataType.CACHE: [StorageLayer.MEMORY, StorageLayer.REDIS],
            DataType.BLOB: [StorageLayer.FILESYSTEM]
        }
        
        # 启动后台清理任务
        self.cleanup_task = None
        self._start_cleanup_task()
    
    def _start_cleanup_task(self):
        """启动清理任务"""
        async def cleanup_loop():
            while True:
                try:
                    await self.database.cleanup_expired()
                    await self.filesystem.cleanup_expired()
                    await asyncio.sleep(3600)  # 每小时清理一次
                except Exception as e:
                    logger.error(f"Cleanup task error: {e}")
                    await asyncio.sleep(300)  # 出错时5分钟后重试
        
        self.cleanup_task = asyncio.create_task(cleanup_loop())
    
    async def get(self, key: str, data_type: DataType = DataType.CACHE) -> Optional[Any]:
        """获取数据，按存储层优先级查找"""
        layers = self.storage_strategy.get(data_type, [StorageLayer.MEMORY])
        
        for layer in layers:
            backend = self.layers[layer]
            try:
                value = await backend.get(key)
                if value is not None:
                    # 如果在较低层找到数据，可以选择提升到更高层
                    await self._promote_data(key, value, data_type, layer)
                    return value
            except Exception as e:
                logger.warning(f"Failed to get from {layer}: {e}")
                continue
        
        return None
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        data_type: DataType = DataType.CACHE,
        ttl: Optional[int] = None
    ) -> bool:
        """设置数据到适当的存储层"""
        layers = self.storage_strategy.get(data_type, [StorageLayer.MEMORY])
        
        success = False
        for layer in layers:
            backend = self.layers[layer]
            try:
                if await backend.set(key, value, ttl):
                    success = True
                else:
                    logger.warning(f"Failed to set to {layer}")
            except Exception as e:
                logger.error(f"Error setting to {layer}: {e}")
        
        return success
    
    async def delete(self, key: str, data_type: DataType = DataType.CACHE) -> bool:
        """从所有相关存储层删除数据"""
        layers = self.storage_strategy.get(data_type, [StorageLayer.MEMORY])
        
        success = False
        for layer in layers:
            backend = self.layers[layer]
            try:
                if await backend.delete(key):
                    success = True
            except Exception as e:
                logger.error(f"Error deleting from {layer}: {e}")
        
        return success
    
    async def exists(self, key: str, data_type: DataType = DataType.CACHE) -> bool:
        """检查数据是否存在"""
        layers = self.storage_strategy.get(data_type, [StorageLayer.MEMORY])
        
        for layer in layers:
            backend = self.layers[layer]
            try:
                if await backend.exists(key):
                    return True
            except Exception as e:
                logger.warning(f"Error checking existence in {layer}: {e}")
        
        return False
    
    async def _promote_data(
        self, 
        key: str, 
        value: Any, 
        data_type: DataType, 
        current_layer: StorageLayer
    ):
        """将数据提升到更高优先级的存储层"""
        layers = self.storage_strategy.get(data_type, [])
        current_index = layers.index(current_layer) if current_layer in layers else len(layers)
        
        # 提升到更高优先级的层
        for i in range(current_index):
            higher_layer = layers[i]
            backend = self.layers[higher_layer]
            try:
                await backend.set(key, value)
                logger.debug(f"Promoted data from {current_layer} to {higher_layer}")
            except Exception as e:
                logger.warning(f"Failed to promote to {higher_layer}: {e}")
    
    async def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        stats = {}
        
        for layer_name, backend in self.layers.items():
            try:
                keys = await backend.list_keys()
                total_size = 0
                
                for key in keys[:100]:  # 限制检查数量避免性能问题
                    size = await backend.get_size(key)
                    if size:
                        total_size += size
                
                stats[layer_name] = {
                    'key_count': len(keys),
                    'estimated_size_bytes': total_size,
                    'sample_keys': keys[:10]  # 示例键
                }
            except Exception as e:
                stats[layer_name] = {'error': str(e)}
        
        return stats
    
    async def migrate_data(
        self, 
        from_layer: StorageLayer, 
        to_layer: StorageLayer,
        pattern: str = "*"
    ) -> int:
        """数据迁移"""
        from_backend = self.layers[from_layer]
        to_backend = self.layers[to_layer]
        
        keys = await from_backend.list_keys(pattern)
        migrated_count = 0
        
        for key in keys:
            try:
                value = await from_backend.get(key)
                if value is not None:
                    if await to_backend.set(key, value):
                        migrated_count += 1
                        logger.debug(f"Migrated {key} from {from_layer} to {to_layer}")
            except Exception as e:
                logger.error(f"Failed to migrate {key}: {e}")
        
        logger.info(f"Migrated {migrated_count} items from {from_layer} to {to_layer}")
        return migrated_count
    
    async def shutdown(self):
        """关闭存储管理器"""
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        # 关闭Redis连接
        if self.redis.redis_client:
            await self.redis.redis_client.close()
        
        # 关闭数据库连接池
        if self.database.pool:
            await self.database.pool.close()


class SessionStorageService:
    """会话存储服务"""
    
    def __init__(self, storage_manager: LayeredStorageManager):
        self.storage = storage_manager
    
    async def save_session(self, session: Session) -> bool:
        """保存会话"""
        key = f"session:{session.session_id}"
        return await self.storage.set(key, session, DataType.SESSION, ttl=86400)  # 24小时TTL
    
    async def load_session(self, session_id: str) -> Optional[Session]:
        """加载会话"""
        key = f"session:{session_id}"
        return await self.storage.get(key, DataType.SESSION)
    
    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        key = f"session:{session_id}"
        return await self.storage.delete(key, DataType.SESSION)
    
    async def save_session_context(self, session_id: str, context: Dict[str, Any]) -> bool:
        """保存会话上下文"""
        key = f"context:{session_id}"
        return await self.storage.set(key, context, DataType.CONTEXT, ttl=3600)  # 1小时TTL
    
    async def load_session_context(self, session_id: str) -> Optional[Dict[str, Any]]:
        """加载会话上下文"""
        key = f"context:{session_id}"
        return await self.storage.get(key, DataType.CONTEXT)
    
    async def save_session_history(self, session_id: str, history: List[Dict[str, Any]]) -> bool:
        """保存会话历史"""
        key = f"history:{session_id}"
        return await self.storage.set(key, history, DataType.HISTORY)
    
    async def load_session_history(self, session_id: str) -> Optional[List[Dict[str, Any]]]:
        """加载会话历史"""
        key = f"history:{session_id}"
        return await self.storage.get(key, DataType.HISTORY)
    
    async def cache_operation_result(
        self, 
        operation_id: str, 
        result: Any, 
        ttl: int = 1800
    ) -> bool:
        """缓存操作结果"""
        key = f"cache:operation:{operation_id}"
        return await self.storage.set(key, result, DataType.CACHE, ttl=ttl)
    
    async def get_cached_operation_result(self, operation_id: str) -> Optional[Any]:
        """获取缓存的操作结果"""
        key = f"cache:operation:{operation_id}"
        return await self.storage.get(key, DataType.CACHE)


# 全局实例
_storage_manager: Optional[LayeredStorageManager] = None
_session_storage_service: Optional[SessionStorageService] = None


def get_storage_manager() -> LayeredStorageManager:
    """获取存储管理器实例"""
    global _storage_manager
    if _storage_manager is None:
        _storage_manager = LayeredStorageManager(
            memory_size=getattr(settings, 'memory_cache_size', 1000),
            redis_url=getattr(settings, 'redis_url', 'redis://localhost:6379/0'),
            database_url=getattr(settings, 'database_url', 'postgresql://user:pass@localhost/db'),
            filesystem_path=getattr(settings, 'storage_path', './storage')
        )
    return _storage_manager


def get_session_storage_service() -> SessionStorageService:
    """获取会话存储服务实例"""
    global _session_storage_service
    if _session_storage_service is None:
        storage_manager = get_storage_manager()
        _session_storage_service = SessionStorageService(storage_manager)
    return _session_storage_service