"""
会话上下文智能压缩模块

该模块实现对会话上下文的智能压缩功能，包括：
1. 基于语义相似度的内容去重
2. 重要信息保留策略
3. 时间窗口压缩
4. 关键词提取和摘要生成
5. 结构化数据压缩
"""

import json
import hashlib
import logging
from typing import Dict, List, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import numpy as np
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class CompressionLevel(Enum):
    """压缩级别枚举"""
    LIGHT = "light"       # 轻度压缩：去重和基本清理
    MEDIUM = "medium"     # 中度压缩：语义合并和摘要
    HEAVY = "heavy"       # 重度压缩：激进压缩和结构化


class ContentType(Enum):
    """内容类型枚举"""
    MESSAGE = "message"
    DIAGNOSTIC = "diagnostic"
    EXECUTION = "execution"
    KNOWLEDGE = "knowledge"
    SYSTEM = "system"
    USER_INPUT = "user_input"


@dataclass
class CompressionRule:
    """压缩规则定义"""
    content_type: ContentType
    max_age_hours: float
    max_count: int
    compression_level: CompressionLevel
    preserve_keywords: List[str]
    merge_similarity_threshold: float = 0.8


@dataclass
class ContextItem:
    """上下文项定义"""
    id: str
    content: str
    content_type: ContentType
    timestamp: datetime
    metadata: Dict[str, Any]
    importance_score: float
    hash_value: str
    compressed: bool = False
    
    def __post_init__(self):
        if not self.hash_value:
            self.hash_value = self._calculate_hash()
    
    def _calculate_hash(self) -> str:
        """计算内容哈希值"""
        content_str = f"{self.content}{self.content_type.value}"
        return hashlib.md5(content_str.encode()).hexdigest()


@dataclass
class CompressionResult:
    """压缩结果"""
    original_count: int
    compressed_count: int
    compression_ratio: float
    preserved_items: List[ContextItem]
    compressed_summary: str
    compression_metadata: Dict[str, Any]


class SemanticAnalyzer:
    """语义分析器"""
    
    def __init__(self):
        self.similarity_cache = {}
    
    async def calculate_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的语义相似度"""
        cache_key = f"{hash(text1)}_{hash(text2)}"
        if cache_key in self.similarity_cache:
            return self.similarity_cache[cache_key]
        
        # 简化的相似度计算（实际应用中可以使用更复杂的NLP模型）
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            similarity = 0.0
        else:
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            similarity = intersection / union if union > 0 else 0.0
        
        self.similarity_cache[cache_key] = similarity
        return similarity
    
    async def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """提取关键词"""
        words = text.lower().split()
        word_freq = defaultdict(int)
        
        # 简单的关键词提取（基于词频）
        for word in words:
            if len(word) > 3:  # 过滤短词
                word_freq[word] += 1
        
        # 返回频率最高的词
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:max_keywords]]
    
    async def generate_summary(self, texts: List[str], max_length: int = 200) -> str:
        """生成文本摘要"""
        if not texts:
            return ""
        
        # 简化的摘要生成（实际应用中可以使用更复杂的摘要算法）
        all_text = " ".join(texts)
        sentences = all_text.split('.')
        
        if len(all_text) <= max_length:
            return all_text
        
        # 选择最重要的句子
        sentence_scores = []
        for sentence in sentences:
            if sentence.strip():
                score = len(sentence.split())  # 简单以长度作为重要性
                sentence_scores.append((sentence.strip(), score))
        
        # 按重要性排序并组合
        sentence_scores.sort(key=lambda x: x[1], reverse=True)
        summary_parts = []
        current_length = 0
        
        for sentence, score in sentence_scores:
            if current_length + len(sentence) <= max_length:
                summary_parts.append(sentence)
                current_length += len(sentence)
            else:
                break
        
        return ". ".join(summary_parts) + "." if summary_parts else all_text[:max_length]


class ImportanceCalculator:
    """重要性计算器"""
    
    def __init__(self):
        self.keyword_weights = {
            "error": 2.0,
            "critical": 2.5,
            "warning": 1.5,
            "success": 1.2,
            "failed": 2.0,
            "timeout": 1.8,
            "exception": 2.0,
        }
    
    def calculate_importance(self, item: ContextItem) -> float:
        """计算上下文项的重要性分数"""
        base_score = 1.0
        
        # 基于内容类型的权重
        type_weights = {
            ContentType.DIAGNOSTIC: 1.5,
            ContentType.EXECUTION: 1.3,
            ContentType.SYSTEM: 1.2,
            ContentType.MESSAGE: 1.0,
            ContentType.KNOWLEDGE: 1.1,
            ContentType.USER_INPUT: 1.4,
        }
        
        score = base_score * type_weights.get(item.content_type, 1.0)
        
        # 基于关键词的权重
        content_lower = item.content.lower()
        for keyword, weight in self.keyword_weights.items():
            if keyword in content_lower:
                score *= weight
        
        # 基于时间的衰减
        age_hours = (datetime.now() - item.timestamp).total_seconds() / 3600
        time_decay = max(0.1, 1.0 - (age_hours / 168))  # 一周内线性衰减
        score *= time_decay
        
        # 基于内容长度的调整
        content_length = len(item.content)
        if content_length > 1000:
            score *= 1.2  # 长内容可能更重要
        elif content_length < 50:
            score *= 0.8  # 短内容可能不太重要
        
        return min(10.0, max(0.1, score))  # 限制在合理范围内


class ContextCompressor:
    """上下文压缩器"""
    
    def __init__(self):
        self.semantic_analyzer = SemanticAnalyzer()
        self.importance_calculator = ImportanceCalculator()
        self.compression_rules = self._load_default_rules()
    
    def _load_default_rules(self) -> Dict[ContentType, CompressionRule]:
        """加载默认压缩规则"""
        return {
            ContentType.MESSAGE: CompressionRule(
                content_type=ContentType.MESSAGE,
                max_age_hours=24,
                max_count=100,
                compression_level=CompressionLevel.MEDIUM,
                preserve_keywords=["error", "critical", "failed"],
                merge_similarity_threshold=0.8
            ),
            ContentType.DIAGNOSTIC: CompressionRule(
                content_type=ContentType.DIAGNOSTIC,
                max_age_hours=72,
                max_count=50,
                compression_level=CompressionLevel.LIGHT,
                preserve_keywords=["diagnosis", "symptom", "cause", "solution"],
                merge_similarity_threshold=0.7
            ),
            ContentType.EXECUTION: CompressionRule(
                content_type=ContentType.EXECUTION,
                max_age_hours=48,
                max_count=200,
                compression_level=CompressionLevel.MEDIUM,
                preserve_keywords=["execute", "result", "status", "response"],
                merge_similarity_threshold=0.9
            ),
            ContentType.KNOWLEDGE: CompressionRule(
                content_type=ContentType.KNOWLEDGE,
                max_age_hours=168,  # 一周
                max_count=30,
                compression_level=CompressionLevel.LIGHT,
                preserve_keywords=["knowledge", "reference", "document"],
                merge_similarity_threshold=0.6
            ),
            ContentType.SYSTEM: CompressionRule(
                content_type=ContentType.SYSTEM,
                max_age_hours=12,
                max_count=500,
                compression_level=CompressionLevel.HEAVY,
                preserve_keywords=["system", "status", "health"],
                merge_similarity_threshold=0.9
            ),
            ContentType.USER_INPUT: CompressionRule(
                content_type=ContentType.USER_INPUT,
                max_age_hours=168,  # 一周
                max_count=50,
                compression_level=CompressionLevel.LIGHT,
                preserve_keywords=["question", "request", "problem"],
                merge_similarity_threshold=0.7
            ),
        }
    
    async def compress_context(self, 
                              context_items: List[ContextItem],
                              target_compression_ratio: float = 0.5) -> CompressionResult:
        """压缩上下文"""
        logger.info(f"开始压缩上下文，原始项目数量: {len(context_items)}")
        
        # 计算重要性分数
        for item in context_items:
            if item.importance_score == 0:
                item.importance_score = self.importance_calculator.calculate_importance(item)
        
        # 按内容类型分组
        type_groups = defaultdict(list)
        for item in context_items:
            type_groups[item.content_type].append(item)
        
        preserved_items = []
        compression_metadata = {}
        
        # 对每个类型组进行压缩
        for content_type, items in type_groups.items():
            rule = self.compression_rules.get(content_type)
            if not rule:
                preserved_items.extend(items)
                continue
            
            compressed_items = await self._compress_group(items, rule)
            preserved_items.extend(compressed_items)
            
            compression_metadata[content_type.value] = {
                "original_count": len(items),
                "compressed_count": len(compressed_items),
                "compression_ratio": 1 - (len(compressed_items) / len(items)) if items else 0
            }
        
        # 生成压缩摘要
        all_content = [item.content for item in context_items]
        compressed_summary = await self.semantic_analyzer.generate_summary(all_content)
        
        # 如果压缩比例不足，进行二次压缩
        current_ratio = len(preserved_items) / len(context_items) if context_items else 1
        if current_ratio > (1 - target_compression_ratio):
            preserved_items = await self._secondary_compression(
                preserved_items, target_compression_ratio
            )
        
        final_ratio = 1 - (len(preserved_items) / len(context_items)) if context_items else 0
        
        result = CompressionResult(
            original_count=len(context_items),
            compressed_count=len(preserved_items),
            compression_ratio=final_ratio,
            preserved_items=preserved_items,
            compressed_summary=compressed_summary,
            compression_metadata=compression_metadata
        )
        
        logger.info(f"压缩完成，压缩比例: {final_ratio:.2%}")
        return result
    
    async def _compress_group(self, 
                             items: List[ContextItem], 
                             rule: CompressionRule) -> List[ContextItem]:
        """压缩单个内容类型组"""
        if not items:
            return []
        
        # 按时间排序
        items.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 应用时间窗口过滤
        cutoff_time = datetime.now() - timedelta(hours=rule.max_age_hours)
        recent_items = [item for item in items if item.timestamp >= cutoff_time]
        
        # 应用数量限制
        if len(recent_items) > rule.max_count:
            # 按重要性排序，保留最重要的项目
            recent_items.sort(key=lambda x: x.importance_score, reverse=True)
            recent_items = recent_items[:rule.max_count]
        
        # 应用去重和语义合并
        if rule.compression_level in [CompressionLevel.MEDIUM, CompressionLevel.HEAVY]:
            recent_items = await self._semantic_merge(recent_items, rule)
        
        # 应用内容压缩
        if rule.compression_level == CompressionLevel.HEAVY:
            recent_items = await self._content_compression(recent_items, rule)
        
        return recent_items
    
    async def _semantic_merge(self, 
                             items: List[ContextItem], 
                             rule: CompressionRule) -> List[ContextItem]:
        """语义合并相似内容"""
        if len(items) <= 1:
            return items
        
        merged_items = []
        processed_indices = set()
        
        for i, item in enumerate(items):
            if i in processed_indices:
                continue
            
            similar_items = [item]
            for j, other_item in enumerate(items[i+1:], i+1):
                if j in processed_indices:
                    continue
                
                similarity = await self.semantic_analyzer.calculate_similarity(
                    item.content, other_item.content
                )
                
                if similarity >= rule.merge_similarity_threshold:
                    similar_items.append(other_item)
                    processed_indices.add(j)
            
            # 合并相似项目
            if len(similar_items) > 1:
                merged_item = await self._merge_items(similar_items, rule)
                merged_items.append(merged_item)
            else:
                merged_items.append(item)
            
            processed_indices.add(i)
        
        return merged_items
    
    async def _merge_items(self, 
                          items: List[ContextItem], 
                          rule: CompressionRule) -> ContextItem:
        """合并多个相似项目"""
        # 选择重要性最高的项目作为基础
        base_item = max(items, key=lambda x: x.importance_score)
        
        # 合并内容
        all_content = [item.content for item in items]
        merged_content = await self.semantic_analyzer.generate_summary(all_content)
        
        # 合并元数据
        merged_metadata = base_item.metadata.copy()
        merged_metadata["merged_from"] = [item.id for item in items]
        merged_metadata["merge_count"] = len(items)
        
        # 计算合并后的重要性分数
        avg_importance = sum(item.importance_score for item in items) / len(items)
        
        return ContextItem(
            id=f"merged_{base_item.id}",
            content=merged_content,
            content_type=base_item.content_type,
            timestamp=base_item.timestamp,
            metadata=merged_metadata,
            importance_score=min(10.0, avg_importance * 1.2),  # 合并项目的重要性略有提升
            hash_value="",
            compressed=True
        )
    
    async def _content_compression(self, 
                                  items: List[ContextItem], 
                                  rule: CompressionRule) -> List[ContextItem]:
        """内容压缩"""
        compressed_items = []
        
        for item in items:
            if len(item.content) > 500:  # 只压缩长内容
                # 提取关键词
                keywords = await self.semantic_analyzer.extract_keywords(item.content)
                
                # 生成压缩内容
                compressed_content = await self.semantic_analyzer.generate_summary(
                    [item.content], max_length=200
                )
                
                # 保留重要关键词
                preserved_keywords = [kw for kw in keywords if kw in rule.preserve_keywords]
                if preserved_keywords:
                    compressed_content += f" [关键词: {', '.join(preserved_keywords)}]"
                
                compressed_item = ContextItem(
                    id=item.id,
                    content=compressed_content,
                    content_type=item.content_type,
                    timestamp=item.timestamp,
                    metadata={**item.metadata, "original_length": len(item.content)},
                    importance_score=item.importance_score,
                    hash_value="",
                    compressed=True
                )
                compressed_items.append(compressed_item)
            else:
                compressed_items.append(item)
        
        return compressed_items
    
    async def _secondary_compression(self, 
                                   items: List[ContextItem], 
                                   target_ratio: float) -> List[ContextItem]:
        """二次压缩"""
        if not items:
            return items
        
        target_count = int(len(items) * (1 - target_ratio))
        if target_count >= len(items):
            return items
        
        # 按重要性排序，保留最重要的项目
        items.sort(key=lambda x: x.importance_score, reverse=True)
        return items[:target_count]
    
    def set_compression_rule(self, content_type: ContentType, rule: CompressionRule):
        """设置压缩规则"""
        self.compression_rules[content_type] = rule
    
    def get_compression_stats(self, items: List[ContextItem]) -> Dict[str, Any]:
        """获取压缩统计信息"""
        stats = {
            "total_items": len(items),
            "by_type": defaultdict(int),
            "by_importance": defaultdict(int),
            "compressed_count": 0,
            "average_age_hours": 0,
        }
        
        now = datetime.now()
        total_age = 0
        
        for item in items:
            stats["by_type"][item.content_type.value] += 1
            
            # 重要性分级
            if item.importance_score >= 3.0:
                stats["by_importance"]["high"] += 1
            elif item.importance_score >= 1.5:
                stats["by_importance"]["medium"] += 1
            else:
                stats["by_importance"]["low"] += 1
            
            if item.compressed:
                stats["compressed_count"] += 1
            
            age_hours = (now - item.timestamp).total_seconds() / 3600
            total_age += age_hours
        
        if items:
            stats["average_age_hours"] = total_age / len(items)
        
        return dict(stats)


class HistoryShardManager:
    """历史数据分片管理器"""
    
    def __init__(self, shard_size_mb: int = 50, max_shards_per_session: int = 100):
        self.shard_size_mb = shard_size_mb
        self.max_shards_per_session = max_shards_per_session
        self.shard_index = {}
    
    async def create_shard(self, 
                          session_id: str, 
                          data: List[ContextItem],
                          shard_type: str = "context") -> str:
        """创建数据分片"""
        shard_id = f"{session_id}_{shard_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 序列化数据
        shard_data = {
            "shard_id": shard_id,
            "session_id": session_id,
            "shard_type": shard_type,
            "created_at": datetime.now().isoformat(),
            "item_count": len(data),
            "items": [asdict(item) for item in data]
        }
        
        # 计算分片大小
        serialized_data = json.dumps(shard_data, ensure_ascii=False)
        shard_size_bytes = len(serialized_data.encode('utf-8'))
        
        # 更新索引
        if session_id not in self.shard_index:
            self.shard_index[session_id] = []
        
        shard_info = {
            "shard_id": shard_id,
            "shard_type": shard_type,
            "created_at": datetime.now(),
            "size_bytes": shard_size_bytes,
            "item_count": len(data),
            "time_range": {
                "start": min(item.timestamp for item in data) if data else None,
                "end": max(item.timestamp for item in data) if data else None
            }
        }
        
        self.shard_index[session_id].append(shard_info)
        
        # 检查分片数量限制
        await self._cleanup_old_shards(session_id)
        
        logger.info(f"创建分片 {shard_id}，大小: {shard_size_bytes/1024/1024:.2f}MB，项目数: {len(data)}")
        return shard_id
    
    async def _cleanup_old_shards(self, session_id: str):
        """清理旧分片"""
        shards = self.shard_index.get(session_id, [])
        if len(shards) <= self.max_shards_per_session:
            return
        
        # 按创建时间排序，删除最旧的分片
        shards.sort(key=lambda x: x["created_at"])
        shards_to_remove = shards[:-self.max_shards_per_session]
        
        for shard_info in shards_to_remove:
            logger.info(f"清理旧分片: {shard_info['shard_id']}")
            shards.remove(shard_info)
    
    def get_shard_info(self, session_id: str) -> List[Dict[str, Any]]:
        """获取会话的分片信息"""
        return self.shard_index.get(session_id, [])
    
    def calculate_optimal_shard_size(self, data_items: List[ContextItem]) -> int:
        """计算最优分片大小"""
        if not data_items:
            return 0
        
        # 估算单个项目的平均大小
        sample_size = min(10, len(data_items))
        sample_items = data_items[:sample_size]
        
        total_size = 0
        for item in sample_items:
            item_data = asdict(item)
            serialized = json.dumps(item_data, ensure_ascii=False)
            total_size += len(serialized.encode('utf-8'))
        
        avg_item_size = total_size / sample_size if sample_size > 0 else 1024
        target_shard_size_bytes = self.shard_size_mb * 1024 * 1024
        
        optimal_count = max(1, int(target_shard_size_bytes / avg_item_size))
        return optimal_count


# 导出主要类
__all__ = [
    'ContextCompressor',
    'HistoryShardManager',
    'ContextItem',
    'CompressionResult',
    'CompressionLevel',
    'ContentType',
    'CompressionRule'
]