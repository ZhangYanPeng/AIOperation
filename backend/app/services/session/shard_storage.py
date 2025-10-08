"""
历史数据分片存储服务

该模块实现历史数据的分片存储功能，包括：
1. 数据分片策略和存储
2. 分片索引管理
3. 分片查询和检索
4. 数据归档和清理
5. 分片合并和优化
"""

import json
import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple, AsyncGenerator
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import aiofiles
import aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, insert, update, delete
import hashlib
import gzip
import pickle
from collections import defaultdict

from .context_compressor import ContextItem, ContextCompressor
from .storage_manager import LayeredStorageManager, StorageType

logger = logging.getLogger(__name__)


class ShardStatus(Enum):
    """分片状态枚举"""
    ACTIVE = "active"           # 活跃状态，可读写
    READONLY = "readonly"       # 只读状态
    ARCHIVED = "archived"       # 已归档状态
    COMPRESSING = "compressing" # 压缩中
    MERGING = "merging"         # 合并中
    ERROR = "error"             # 错误状态


class ShardStorageType(Enum):
    """分片存储类型"""
    MEMORY = "memory"       # 内存存储
    REDIS = "redis"         # Redis存储
    DATABASE = "database"   # 数据库存储
    FILESYSTEM = "filesystem"  # 文件系统存储


@dataclass
class ShardMetadata:
    """分片元数据"""
    shard_id: str
    session_id: str
    shard_type: str
    status: ShardStatus
    storage_type: ShardStorageType
    created_at: datetime
    updated_at: datetime
    size_bytes: int
    item_count: int
    compression_ratio: float
    time_range_start: Optional[datetime]
    time_range_end: Optional[datetime]
    checksum: str
    tags: List[str]
    metadata: Dict[str, Any]


@dataclass
class ShardQuery:
    """分片查询条件"""
    session_id: Optional[str] = None
    shard_type: Optional[str] = None
    status: Optional[ShardStatus] = None
    time_range_start: Optional[datetime] = None
    time_range_end: Optional[datetime] = None
    tags: Optional[List[str]] = None
    limit: int = 100
    offset: int = 0


class ShardIndexManager:
    """分片索引管理器"""
    
    def __init__(self, storage_manager: LayeredStorageManager):
        self.storage = storage_manager
        self.index_cache = {}
        self.lock = asyncio.Lock()
    
    async def create_index(self, metadata: ShardMetadata):
        """创建分片索引"""
        async with self.lock:
            index_key = f"shard_index:{metadata.session_id}"
            
            # 构建索引条目
            index_entry = {
                "shard_id": metadata.shard_id,
                "shard_type": metadata.shard_type,
                "status": metadata.status.value,
                "storage_type": metadata.storage_type.value,
                "created_at": metadata.created_at.isoformat(),
                "updated_at": metadata.updated_at.isoformat(),
                "size_bytes": metadata.size_bytes,
                "item_count": metadata.item_count,
                "compression_ratio": metadata.compression_ratio,
                "time_range_start": metadata.time_range_start.isoformat() if metadata.time_range_start else None,
                "time_range_end": metadata.time_range_end.isoformat() if metadata.time_range_end else None,
                "checksum": metadata.checksum,
                "tags": metadata.tags,
                "metadata": metadata.metadata
            }
            
            # 存储到分层存储系统
            await self.storage.store(
                key=f"{index_key}:{metadata.shard_id}",
                data=index_entry,
                storage_type=StorageType.DATABASE,
                metadata={"type": "shard_index", "session_id": metadata.session_id}
            )
            
            # 更新缓存
            if metadata.session_id not in self.index_cache:
                self.index_cache[metadata.session_id] = {}
            self.index_cache[metadata.session_id][metadata.shard_id] = index_entry
            
            logger.debug(f"创建分片索引: {metadata.shard_id}")
    
    async def update_index(self, metadata: ShardMetadata):
        """更新分片索引"""
        async with self.lock:
            index_key = f"shard_index:{metadata.session_id}:{metadata.shard_id}"
            
            # 更新元数据
            metadata.updated_at = datetime.now()
            
            index_entry = {
                "shard_id": metadata.shard_id,
                "shard_type": metadata.shard_type,
                "status": metadata.status.value,
                "storage_type": metadata.storage_type.value,
                "created_at": metadata.created_at.isoformat(),
                "updated_at": metadata.updated_at.isoformat(),
                "size_bytes": metadata.size_bytes,
                "item_count": metadata.item_count,
                "compression_ratio": metadata.compression_ratio,
                "time_range_start": metadata.time_range_start.isoformat() if metadata.time_range_start else None,
                "time_range_end": metadata.time_range_end.isoformat() if metadata.time_range_end else None,
                "checksum": metadata.checksum,
                "tags": metadata.tags,
                "metadata": metadata.metadata
            }
            
            # 更新存储
            await self.storage.store(
                key=index_key,
                data=index_entry,
                storage_type=StorageType.DATABASE,
                metadata={"type": "shard_index", "session_id": metadata.session_id}
            )
            
            # 更新缓存
            if metadata.session_id in self.index_cache:
                self.index_cache[metadata.session_id][metadata.shard_id] = index_entry
    
    async def delete_index(self, session_id: str, shard_id: str):
        """删除分片索引"""
        async with self.lock:
            index_key = f"shard_index:{session_id}:{shard_id}"
            
            # 从存储中删除
            await self.storage.delete(index_key, StorageType.DATABASE)
            
            # 从缓存中删除
            if session_id in self.index_cache:
                self.index_cache[session_id].pop(shard_id, None)
                if not self.index_cache[session_id]:
                    del self.index_cache[session_id]
            
            logger.debug(f"删除分片索引: {shard_id}")
    
    async def query_shards(self, query: ShardQuery) -> List[ShardMetadata]:
        """查询分片"""
        matching_shards = []
        
        # 如果指定了会话ID，只查询该会话的分片
        if query.session_id:
            session_shards = await self._get_session_shards(query.session_id)
            candidate_shards = {query.session_id: session_shards}
        else:
            # 查询所有会话的分片
            candidate_shards = {}
            for session_id in self.index_cache.keys():
                session_shards = await self._get_session_shards(session_id)
                candidate_shards[session_id] = session_shards
        
        # 应用过滤条件
        for session_id, shards in candidate_shards.items():
            for shard_id, shard_data in shards.items():
                if self._matches_query(shard_data, query):
                    metadata = self._data_to_metadata(shard_data)
                    matching_shards.append(metadata)
        
        # 排序和分页
        matching_shards.sort(key=lambda x: x.created_at, reverse=True)
        start_idx = query.offset
        end_idx = start_idx + query.limit
        
        return matching_shards[start_idx:end_idx]
    
    async def _get_session_shards(self, session_id: str) -> Dict[str, Dict]:
        """获取会话的所有分片"""
        if session_id in self.index_cache:
            return self.index_cache[session_id]
        
        # 从存储中加载
        index_key_pattern = f"shard_index:{session_id}"
        try:
            data = await self.storage.retrieve(
                index_key_pattern, 
                StorageType.DATABASE,
                metadata={"type": "shard_index", "session_id": session_id}
            )
            
            session_shards = {}
            if data and isinstance(data, dict):
                for key, value in data.items():
                    if key.startswith(f"{index_key_pattern}:"):
                        shard_id = key.split(":")[-1]
                        session_shards[shard_id] = value
            
            self.index_cache[session_id] = session_shards
            return session_shards
            
        except Exception as e:
            logger.warning(f"加载会话分片索引失败 {session_id}: {e}")
            return {}
    
    def _matches_query(self, shard_data: Dict, query: ShardQuery) -> bool:
        """检查分片是否匹配查询条件"""
        # 检查分片类型
        if query.shard_type and shard_data.get("shard_type") != query.shard_type:
            return False
        
        # 检查状态
        if query.status and shard_data.get("status") != query.status.value:
            return False
        
        # 检查时间范围
        if query.time_range_start or query.time_range_end:
            shard_start = shard_data.get("time_range_start")
            shard_end = shard_data.get("time_range_end")
            
            if shard_start:
                shard_start = datetime.fromisoformat(shard_start)
            if shard_end:
                shard_end = datetime.fromisoformat(shard_end)
            
            if query.time_range_start and shard_end and shard_end < query.time_range_start:
                return False
            if query.time_range_end and shard_start and shard_start > query.time_range_end:
                return False
        
        # 检查标签
        if query.tags:
            shard_tags = shard_data.get("tags", [])
            if not any(tag in shard_tags for tag in query.tags):
                return False
        
        return True
    
    def _data_to_metadata(self, shard_data: Dict) -> ShardMetadata:
        """将数据转换为分片元数据"""
        return ShardMetadata(
            shard_id=shard_data["shard_id"],
            session_id=shard_data.get("session_id", ""),
            shard_type=shard_data["shard_type"],
            status=ShardStatus(shard_data["status"]),
            storage_type=ShardStorageType(shard_data["storage_type"]),
            created_at=datetime.fromisoformat(shard_data["created_at"]),
            updated_at=datetime.fromisoformat(shard_data["updated_at"]),
            size_bytes=shard_data["size_bytes"],
            item_count=shard_data["item_count"],
            compression_ratio=shard_data["compression_ratio"],
            time_range_start=datetime.fromisoformat(shard_data["time_range_start"]) if shard_data.get("time_range_start") else None,
            time_range_end=datetime.fromisoformat(shard_data["time_range_end"]) if shard_data.get("time_range_end") else None,
            checksum=shard_data["checksum"],
            tags=shard_data.get("tags", []),
            metadata=shard_data.get("metadata", {})
        )


class ShardStorageEngine:
    """分片存储引擎"""
    
    def __init__(self, storage_manager: LayeredStorageManager):
        self.storage = storage_manager
        self.compressor = ContextCompressor()
        
    async def store_shard(self, 
                         shard_id: str, 
                         data: List[ContextItem], 
                         storage_type: ShardStorageType = ShardStorageType.FILESYSTEM,
                         compress: bool = True) -> str:
        """存储分片数据"""
        try:
            # 准备数据
            shard_data = {
                "shard_id": shard_id,
                "timestamp": datetime.now().isoformat(),
                "item_count": len(data),
                "items": [asdict(item) for item in data]
            }
            
            # 序列化数据
            serialized_data = json.dumps(shard_data, ensure_ascii=False, indent=2)
            
            # 压缩数据
            if compress:
                compressed_data = gzip.compress(serialized_data.encode('utf-8'))
                final_data = compressed_data
                compression_ratio = len(compressed_data) / len(serialized_data.encode('utf-8'))
            else:
                final_data = serialized_data.encode('utf-8')
                compression_ratio = 1.0
            
            # 计算校验和
            checksum = hashlib.sha256(final_data).hexdigest()
            
            # 根据存储类型选择存储位置
            storage_mapping = {
                ShardStorageType.MEMORY: StorageType.MEMORY,
                ShardStorageType.REDIS: StorageType.CACHE,
                ShardStorageType.DATABASE: StorageType.DATABASE,
                ShardStorageType.FILESYSTEM: StorageType.BLOB
            }
            
            target_storage = storage_mapping[storage_type]
            
            # 存储数据
            await self.storage.store(
                key=f"shard_data:{shard_id}",
                data=final_data,
                storage_type=target_storage,
                metadata={
                    "type": "shard_data",
                    "shard_id": shard_id,
                    "compressed": compress,
                    "compression_ratio": compression_ratio,
                    "checksum": checksum,
                    "item_count": len(data)
                }
            )
            
            logger.info(f"分片数据存储完成: {shard_id}, 大小: {len(final_data)} bytes, 压缩比: {compression_ratio:.2%}")
            return checksum
            
        except Exception as e:
            logger.error(f"存储分片数据失败 {shard_id}: {e}")
            raise
    
    async def load_shard(self, shard_id: str, storage_type: ShardStorageType) -> List[ContextItem]:
        """加载分片数据"""
        try:
            # 根据存储类型选择存储位置
            storage_mapping = {
                ShardStorageType.MEMORY: StorageType.MEMORY,
                ShardStorageType.REDIS: StorageType.CACHE,
                ShardStorageType.DATABASE: StorageType.DATABASE,
                ShardStorageType.FILESYSTEM: StorageType.BLOB
            }
            
            target_storage = storage_mapping[storage_type]
            
            # 加载数据
            raw_data = await self.storage.retrieve(
                key=f"shard_data:{shard_id}",
                storage_type=target_storage,
                metadata={"type": "shard_data", "shard_id": shard_id}
            )
            
            if not raw_data:
                logger.warning(f"分片数据不存在: {shard_id}")
                return []
            
            # 尝试解压缩
            try:
                if isinstance(raw_data, bytes):
                    try:
                        # 尝试gzip解压缩
                        decompressed_data = gzip.decompress(raw_data)
                        json_data = decompressed_data.decode('utf-8')
                    except:
                        # 如果解压缩失败，假设是未压缩的数据
                        json_data = raw_data.decode('utf-8')
                else:
                    json_data = raw_data
                
                # 解析JSON
                shard_data = json.loads(json_data)
                
                # 转换为ContextItem对象
                context_items = []
                for item_data in shard_data.get("items", []):
                    # 恢复datetime对象
                    if "timestamp" in item_data and isinstance(item_data["timestamp"], str):
                        item_data["timestamp"] = datetime.fromisoformat(item_data["timestamp"])
                    
                    context_item = ContextItem(**item_data)
                    context_items.append(context_item)
                
                logger.debug(f"加载分片数据完成: {shard_id}, 项目数: {len(context_items)}")
                return context_items
                
            except Exception as e:
                logger.error(f"解析分片数据失败 {shard_id}: {e}")
                return []
                
        except Exception as e:
            logger.error(f"加载分片数据失败 {shard_id}: {e}")
            return []
    
    async def delete_shard(self, shard_id: str, storage_type: ShardStorageType):
        """删除分片数据"""
        try:
            storage_mapping = {
                ShardStorageType.MEMORY: StorageType.MEMORY,
                ShardStorageType.REDIS: StorageType.CACHE,
                ShardStorageType.DATABASE: StorageType.DATABASE,
                ShardStorageType.FILESYSTEM: StorageType.BLOB
            }
            
            target_storage = storage_mapping[storage_type]
            
            await self.storage.delete(
                key=f"shard_data:{shard_id}",
                storage_type=target_storage
            )
            
            logger.info(f"删除分片数据: {shard_id}")
            
        except Exception as e:
            logger.error(f"删除分片数据失败 {shard_id}: {e}")
            raise


class HistoryShardService:
    """历史数据分片服务"""
    
    def __init__(self, storage_manager: LayeredStorageManager):
        self.storage_manager = storage_manager
        self.index_manager = ShardIndexManager(storage_manager)
        self.storage_engine = ShardStorageEngine(storage_manager)
        self.compressor = ContextCompressor()
        
        # 配置参数
        self.max_shard_size_mb = 50
        self.max_shards_per_session = 100
        self.auto_archive_days = 30
        self.auto_merge_threshold = 0.3
    
    async def create_shard(self, 
                          session_id: str,
                          data: List[ContextItem],
                          shard_type: str = "context",
                          storage_type: ShardStorageType = ShardStorageType.FILESYSTEM,
                          compress: bool = True,
                          tags: List[str] = None) -> str:
        """创建新分片"""
        if not data:
            raise ValueError("数据为空，无法创建分片")
        
        # 生成分片ID
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        shard_id = f"{session_id}_{shard_type}_{timestamp}"
        
        try:
            # 存储分片数据
            checksum = await self.storage_engine.store_shard(
                shard_id=shard_id,
                data=data,
                storage_type=storage_type,
                compress=compress
            )
            
            # 计算时间范围
            timestamps = [item.timestamp for item in data]
            time_range_start = min(timestamps) if timestamps else None
            time_range_end = max(timestamps) if timestamps else None
            
            # 估算数据大小
            data_size = sum(len(asdict(item).__str__()) for item in data)
            
            # 创建元数据
            metadata = ShardMetadata(
                shard_id=shard_id,
                session_id=session_id,
                shard_type=shard_type,
                status=ShardStatus.ACTIVE,
                storage_type=storage_type,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                size_bytes=data_size,
                item_count=len(data),
                compression_ratio=0.6 if compress else 1.0,  # 估算压缩比
                time_range_start=time_range_start,
                time_range_end=time_range_end,
                checksum=checksum,
                tags=tags or [],
                metadata={"compressed": compress, "storage_type": storage_type.value}
            )
            
            # 创建索引
            await self.index_manager.create_index(metadata)
            
            # 检查是否需要清理旧分片
            await self._cleanup_old_shards(session_id)
            
            logger.info(f"创建分片成功: {shard_id}, 项目数: {len(data)}")
            return shard_id
            
        except Exception as e:
            logger.error(f"创建分片失败: {e}")
            raise
    
    async def get_shard_data(self, shard_id: str) -> List[ContextItem]:
        """获取分片数据"""
        # 首先查询分片元数据
        query = ShardQuery()
        all_shards = await self.index_manager.query_shards(query)
        
        target_shard = None
        for shard in all_shards:
            if shard.shard_id == shard_id:
                target_shard = shard
                break
        
        if not target_shard:
            logger.warning(f"分片不存在: {shard_id}")
            return []
        
        # 加载分片数据
        return await self.storage_engine.load_shard(shard_id, target_shard.storage_type)
    
    async def query_data_by_time_range(self, 
                                      session_id: str,
                                      start_time: datetime,
                                      end_time: datetime,
                                      shard_type: str = None) -> List[ContextItem]:
        """按时间范围查询数据"""
        # 查询相关分片
        query = ShardQuery(
            session_id=session_id,
            shard_type=shard_type,
            time_range_start=start_time,
            time_range_end=end_time
        )
        
        matching_shards = await self.index_manager.query_shards(query)
        
        # 加载所有匹配分片的数据
        all_data = []
        for shard in matching_shards:
            shard_data = await self.storage_engine.load_shard(shard.shard_id, shard.storage_type)
            
            # 过滤时间范围内的数据
            filtered_data = [
                item for item in shard_data
                if start_time <= item.timestamp <= end_time
            ]
            all_data.extend(filtered_data)
        
        # 按时间排序
        all_data.sort(key=lambda x: x.timestamp)
        return all_data
    
    async def compress_and_archive_old_shards(self, session_id: str, days_old: int = None):
        """压缩和归档旧分片"""
        if days_old is None:
            days_old = self.auto_archive_days
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        # 查询旧分片
        query = ShardQuery(
            session_id=session_id,
            status=ShardStatus.ACTIVE
        )
        
        all_shards = await self.index_manager.query_shards(query)
        old_shards = [shard for shard in all_shards if shard.created_at < cutoff_date]
        
        for shard in old_shards:
            try:
                # 加载数据
                data = await self.storage_engine.load_shard(shard.shard_id, shard.storage_type)
                
                if not data:
                    continue
                
                # 压缩数据
                compression_result = await self.compressor.compress_context(data, target_compression_ratio=0.7)
                
                # 重新存储压缩后的数据
                new_checksum = await self.storage_engine.store_shard(
                    shard_id=shard.shard_id,
                    data=compression_result.preserved_items,
                    storage_type=ShardStorageType.FILESYSTEM,  # 归档到文件系统
                    compress=True
                )
                
                # 更新元数据
                shard.status = ShardStatus.ARCHIVED
                shard.storage_type = ShardStorageType.FILESYSTEM
                shard.compression_ratio = compression_result.compression_ratio
                shard.item_count = compression_result.compressed_count
                shard.checksum = new_checksum
                shard.metadata["archived_at"] = datetime.now().isoformat()
                shard.metadata["original_count"] = compression_result.original_count
                
                await self.index_manager.update_index(shard)
                
                logger.info(f"分片归档完成: {shard.shard_id}, 压缩比: {compression_result.compression_ratio:.2%}")
                
            except Exception as e:
                logger.error(f"归档分片失败 {shard.shard_id}: {e}")
    
    async def delete_shard(self, shard_id: str):
        """删除分片"""
        try:
            # 查询分片信息
            query = ShardQuery()
            all_shards = await self.index_manager.query_shards(query)
            
            target_shard = None
            for shard in all_shards:
                if shard.shard_id == shard_id:
                    target_shard = shard
                    break
            
            if not target_shard:
                logger.warning(f"分片不存在: {shard_id}")
                return
            
            # 删除分片数据
            await self.storage_engine.delete_shard(shard_id, target_shard.storage_type)
            
            # 删除索引
            await self.index_manager.delete_index(target_shard.session_id, shard_id)
            
            logger.info(f"删除分片: {shard_id}")
            
        except Exception as e:
            logger.error(f"删除分片失败 {shard_id}: {e}")
            raise
    
    async def _cleanup_old_shards(self, session_id: str):
        """清理旧分片"""
        # 查询会话的所有分片
        query = ShardQuery(session_id=session_id)
        all_shards = await self.index_manager.query_shards(query)
        
        if len(all_shards) <= self.max_shards_per_session:
            return
        
        # 按创建时间排序，删除最旧的分片
        all_shards.sort(key=lambda x: x.created_at)
        shards_to_remove = all_shards[:-self.max_shards_per_session]
        
        for shard in shards_to_remove:
            try:
                await self.delete_shard(shard.shard_id)
                logger.info(f"清理旧分片: {shard.shard_id}")
            except Exception as e:
                logger.error(f"清理分片失败 {shard.shard_id}: {e}")
    
    def get_shard_statistics(self, session_id: str) -> Dict[str, Any]:
        """获取分片统计信息"""
        # 这个方法可以后续扩展，返回分片的统计信息
        return {
            "max_shard_size_mb": self.max_shard_size_mb,
            "max_shards_per_session": self.max_shards_per_session,
            "auto_archive_days": self.auto_archive_days,
            "auto_merge_threshold": self.auto_merge_threshold
        }


# 导出主要类
__all__ = [
    'ShardIndexManager',
    'ShardStorageEngine', 
    'HistoryShardService',
    'ShardMetadata',
    'ShardQuery',
    'ShardStatus',
    'ShardStorageType'
]