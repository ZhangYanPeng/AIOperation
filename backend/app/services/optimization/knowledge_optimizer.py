"""
知识库优化反馈循环和自动优化机制

该模块实现知识库的持续优化功能，包括：
1. 反馈数据收集和分析
2. 知识质量自动评估
3. 知识内容自动更新
4. 知识推荐算法优化
5. 用户行为分析和知识补充
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import numpy as np
from collections import defaultdict, Counter
import statistics
import math

logger = logging.getLogger(__name__)


class FeedbackType(Enum):
    """反馈类型枚举"""
    KNOWLEDGE_QUALITY = "knowledge_quality"     # 知识质量反馈
    RELEVANCE_RATING = "relevance_rating"       # 相关性评分
    EFFECTIVENESS = "effectiveness"             # 有效性反馈
    COMPLETENESS = "completeness"               # 完整性反馈
    ACCURACY = "accuracy"                       # 准确性反馈
    USEFULNESS = "usefulness"                   # 有用性反馈
    MISSING_KNOWLEDGE = "missing_knowledge"     # 缺失知识反馈


class OptimizationAction(Enum):
    """优化动作枚举"""
    UPDATE_CONTENT = "update_content"           # 更新内容
    REMOVE_CONTENT = "remove_content"           # 移除内容
    MERGE_CONTENT = "merge_content"             # 合并内容
    SPLIT_CONTENT = "split_content"             # 拆分内容
    ADD_TAGS = "add_tags"                       # 添加标签
    UPDATE_PRIORITY = "update_priority"         # 更新优先级
    CREATE_NEW = "create_new"                   # 创建新知识
    DEPRECATE = "deprecate"                     # 废弃知识


class OptimizationStatus(Enum):
    """优化状态枚举"""
    PENDING = "pending"           # 待处理
    IN_PROGRESS = "in_progress"   # 处理中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    CANCELLED = "cancelled"       # 已取消


@dataclass
class KnowledgeFeedback:
    """知识反馈"""
    feedback_id: str
    knowledge_id: str
    session_id: str
    user_id: str
    feedback_type: FeedbackType
    rating: float  # 1-5分或0-1的有效性
    comment: str
    context: Dict[str, Any]  # 使用场景和上下文
    timestamp: datetime
    metadata: Dict[str, Any]


@dataclass
class KnowledgeMetrics:
    """知识指标"""
    knowledge_id: str
    usage_count: int
    positive_feedback_count: int
    negative_feedback_count: int
    average_rating: float
    relevance_score: float
    effectiveness_score: float
    last_used: datetime
    last_updated: datetime
    quality_score: float
    confidence_level: float
    metadata: Dict[str, Any]


@dataclass
class OptimizationTask:
    """优化任务"""
    task_id: str
    knowledge_id: str
    action: OptimizationAction
    priority: int  # 1-10，10为最高优先级
    reason: str
    proposed_changes: Dict[str, Any]
    estimated_impact: float
    status: OptimizationStatus
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]


@dataclass
class OptimizationResult:
    """优化结果"""
    task_id: str
    success: bool
    changes_applied: Dict[str, Any]
    impact_measured: float
    execution_time: float
    errors: List[str]
    metadata: Dict[str, Any]


class KnowledgeFeedbackCollector:
    """知识反馈收集器"""
    
    def __init__(self):
        self.feedbacks = {}  # feedback_id -> KnowledgeFeedback
        self.knowledge_feedbacks = defaultdict(list)  # knowledge_id -> [feedback_ids]
        
    async def collect_explicit_feedback(self,
                                      knowledge_id: str,
                                      session_id: str,
                                      user_id: str,
                                      feedback_type: FeedbackType,
                                      rating: float,
                                      comment: str = "",
                                      context: Dict[str, Any] = None) -> str:
        """收集显式反馈"""
        feedback_id = f"feedback_{knowledge_id}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        feedback = KnowledgeFeedback(
            feedback_id=feedback_id,
            knowledge_id=knowledge_id,
            session_id=session_id,
            user_id=user_id,
            feedback_type=feedback_type,
            rating=rating,
            comment=comment,
            context=context or {},
            timestamp=datetime.now(),
            metadata={"source": "explicit"}
        )
        
        self.feedbacks[feedback_id] = feedback
        self.knowledge_feedbacks[knowledge_id].append(feedback_id)
        
        logger.info(f"收集到显式反馈: {feedback_id} for knowledge {knowledge_id}")
        return feedback_id
    
    async def collect_implicit_feedback(self,
                                      knowledge_id: str,
                                      session_id: str,
                                      user_id: str,
                                      usage_context: Dict[str, Any]) -> str:
        """收集隐式反馈"""
        # 基于使用行为推断反馈
        feedback_score = self._calculate_implicit_score(usage_context)
        
        feedback_id = f"feedback_{knowledge_id}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        feedback = KnowledgeFeedback(
            feedback_id=feedback_id,
            knowledge_id=knowledge_id,
            session_id=session_id,
            user_id=user_id,
            feedback_type=FeedbackType.USEFULNESS,
            rating=feedback_score,
            comment="",
            context=usage_context,
            timestamp=datetime.now(),
            metadata={"source": "implicit", "inference_method": "usage_behavior"}
        )
        
        self.feedbacks[feedback_id] = feedback
        self.knowledge_feedbacks[knowledge_id].append(feedback_id)
        
        logger.debug(f"收集到隐式反馈: {feedback_id} for knowledge {knowledge_id}, score: {feedback_score}")
        return feedback_id
    
    def _calculate_implicit_score(self, usage_context: Dict[str, Any]) -> float:
        """计算隐式反馈分数"""
        score = 3.0  # 基础分数
        
        # 基于使用时长
        usage_duration = usage_context.get("usage_duration_seconds", 0)
        if usage_duration > 60:  # 超过1分钟认为有用
            score += 0.5
        elif usage_duration < 10:  # 少于10秒可能不太有用
            score -= 0.5
        
        # 基于后续操作
        follow_up_actions = usage_context.get("follow_up_actions", [])
        if "applied_solution" in follow_up_actions:
            score += 1.0
        if "requested_more_info" in follow_up_actions:
            score += 0.3
        if "immediately_closed" in follow_up_actions:
            score -= 0.8
        
        # 基于问题解决状态
        problem_resolved = usage_context.get("problem_resolved", None)
        if problem_resolved is True:
            score += 1.0
        elif problem_resolved is False:
            score -= 1.0
        
        # 基于重复使用
        repeat_usage = usage_context.get("repeat_usage", False)
        if repeat_usage:
            score += 0.5
        
        # 限制在1-5范围内
        return max(1.0, min(5.0, score))
    
    def get_knowledge_feedbacks(self, knowledge_id: str) -> List[KnowledgeFeedback]:
        """获取特定知识的所有反馈"""
        feedback_ids = self.knowledge_feedbacks.get(knowledge_id, [])
        return [self.feedbacks[fid] for fid in feedback_ids if fid in self.feedbacks]


class KnowledgeMetricsCalculator:
    """知识指标计算器"""
    
    def __init__(self, feedback_collector: KnowledgeFeedbackCollector):
        self.feedback_collector = feedback_collector
        self.knowledge_metrics = {}  # knowledge_id -> KnowledgeMetrics
        
    async def calculate_metrics(self, knowledge_id: str) -> KnowledgeMetrics:
        """计算知识指标"""
        feedbacks = self.feedback_collector.get_knowledge_feedbacks(knowledge_id)
        
        if not feedbacks:
            # 如果没有反馈，返回默认指标
            return KnowledgeMetrics(
                knowledge_id=knowledge_id,
                usage_count=0,
                positive_feedback_count=0,
                negative_feedback_count=0,
                average_rating=3.0,  # 中性默认值
                relevance_score=0.5,
                effectiveness_score=0.5,
                last_used=datetime.now(),
                last_updated=datetime.now(),
                quality_score=0.5,
                confidence_level=0.1,  # 低置信度
                metadata={"last_calculated": datetime.now().isoformat()}
            )
        
        # 计算基础指标
        usage_count = len(feedbacks)
        ratings = [f.rating for f in feedbacks if f.rating > 0]
        average_rating = statistics.mean(ratings) if ratings else 3.0
        
        positive_count = len([f for f in feedbacks if f.rating >= 4.0])
        negative_count = len([f for f in feedbacks if f.rating <= 2.0])
        
        # 计算相关性分数
        relevance_feedbacks = [f for f in feedbacks if f.feedback_type == FeedbackType.RELEVANCE_RATING]
        relevance_score = statistics.mean([f.rating for f in relevance_feedbacks]) / 5.0 if relevance_feedbacks else 0.5
        
        # 计算有效性分数
        effectiveness_feedbacks = [f for f in feedbacks if f.feedback_type == FeedbackType.EFFECTIVENESS]
        effectiveness_score = statistics.mean([f.rating for f in effectiveness_feedbacks]) / 5.0 if effectiveness_feedbacks else 0.5
        
        # 计算综合质量分数
        quality_score = self._calculate_quality_score(feedbacks, average_rating, usage_count)
        
        # 计算置信度
        confidence_level = self._calculate_confidence_level(usage_count, len(ratings))
        
        # 获取时间信息
        timestamps = [f.timestamp for f in feedbacks]
        last_used = max(timestamps) if timestamps else datetime.now()
        
        metrics = KnowledgeMetrics(
            knowledge_id=knowledge_id,
            usage_count=usage_count,
            positive_feedback_count=positive_count,
            negative_feedback_count=negative_count,
            average_rating=average_rating,
            relevance_score=relevance_score,
            effectiveness_score=effectiveness_score,
            last_used=last_used,
            last_updated=datetime.now(),
            quality_score=quality_score,
            confidence_level=confidence_level,
            metadata={
                "last_calculated": datetime.now().isoformat(),
                "feedback_count": len(feedbacks),
                "rating_count": len(ratings)
            }
        )
        
        self.knowledge_metrics[knowledge_id] = metrics
        return metrics
    
    def _calculate_quality_score(self, feedbacks: List[KnowledgeFeedback], average_rating: float, usage_count: int) -> float:
        """计算质量分数"""
        # 基础质量分数（基于平均评分）
        base_score = (average_rating - 1) / 4  # 转换到0-1范围
        
        # 使用频次调整
        usage_boost = min(0.2, usage_count * 0.01)  # 使用越多，质量分数越高（最多增加0.2）
        
        # 反馈一致性调整
        ratings = [f.rating for f in feedbacks if f.rating > 0]
        if len(ratings) > 1:
            rating_std = statistics.stdev(ratings)
            consistency_penalty = min(0.1, rating_std * 0.02)  # 评分越分散，质量分数越低
        else:
            consistency_penalty = 0
        
        # 最近使用时间调整
        recent_feedbacks = [f for f in feedbacks if (datetime.now() - f.timestamp).days <= 30]
        recency_boost = min(0.1, len(recent_feedbacks) * 0.02)
        
        quality_score = base_score + usage_boost + recency_boost - consistency_penalty
        return max(0.0, min(1.0, quality_score))
    
    def _calculate_confidence_level(self, usage_count: int, rating_count: int) -> float:
        """计算置信度"""
        # 基于样本数量的置信度
        sample_confidence = min(1.0, rating_count / 20)  # 20个评分达到满置信度
        
        # 基于使用次数的置信度
        usage_confidence = min(1.0, usage_count / 50)  # 50次使用达到满置信度
        
        # 综合置信度
        confidence = (sample_confidence + usage_confidence) / 2
        return confidence
    
    def get_metrics(self, knowledge_id: str) -> Optional[KnowledgeMetrics]:
        """获取知识指标"""
        return self.knowledge_metrics.get(knowledge_id)


class KnowledgeOptimizer:
    """知识优化器"""
    
    def __init__(self, 
                 feedback_collector: KnowledgeFeedbackCollector,
                 metrics_calculator: KnowledgeMetricsCalculator):
        self.feedback_collector = feedback_collector
        self.metrics_calculator = metrics_calculator
        self.optimization_tasks = {}  # task_id -> OptimizationTask
        self.optimization_results = {}  # task_id -> OptimizationResult
        
    async def analyze_optimization_needs(self, knowledge_ids: List[str] = None) -> List[OptimizationTask]:
        """分析优化需求"""
        optimization_tasks = []
        
        # 如果没有指定知识ID，分析所有有反馈的知识
        if not knowledge_ids:
            knowledge_ids = list(self.feedback_collector.knowledge_feedbacks.keys())
        
        for knowledge_id in knowledge_ids:
            metrics = await self.metrics_calculator.calculate_metrics(knowledge_id)
            tasks = await self._identify_optimization_opportunities(knowledge_id, metrics)
            optimization_tasks.extend(tasks)
        
        # 按优先级排序
        optimization_tasks.sort(key=lambda x: x.priority, reverse=True)
        
        # 存储任务
        for task in optimization_tasks:
            self.optimization_tasks[task.task_id] = task
        
        logger.info(f"识别出 {len(optimization_tasks)} 个优化任务")
        return optimization_tasks
    
    async def _identify_optimization_opportunities(self, 
                                                  knowledge_id: str, 
                                                  metrics: KnowledgeMetrics) -> List[OptimizationTask]:
        """识别优化机会"""
        tasks = []
        
        # 低质量内容需要更新或移除
        if metrics.quality_score < 0.3 and metrics.confidence_level > 0.5:
            if metrics.average_rating < 2.5:
                task = self._create_optimization_task(
                    knowledge_id=knowledge_id,
                    action=OptimizationAction.REMOVE_CONTENT,
                    priority=8,
                    reason="质量分数过低且用户评分差",
                    proposed_changes={"action": "remove", "reason": "poor_quality"},
                    estimated_impact=0.3
                )
                tasks.append(task)
            else:
                task = self._create_optimization_task(
                    knowledge_id=knowledge_id,
                    action=OptimizationAction.UPDATE_CONTENT,
                    priority=7,
                    reason="质量分数偏低，需要内容更新",
                    proposed_changes={"action": "content_review", "focus": "quality_improvement"},
                    estimated_impact=0.4
                )
                tasks.append(task)
        
        # 使用频率高但评分一般的知识需要优化
        if metrics.usage_count > 10 and 2.5 <= metrics.average_rating <= 3.5:
            task = self._create_optimization_task(
                knowledge_id=knowledge_id,
                action=OptimizationAction.UPDATE_CONTENT,
                priority=6,
                reason="使用频率高但满意度一般，有很大优化空间",
                proposed_changes={"action": "enhance_content", "focus": "user_satisfaction"},
                estimated_impact=0.6
            )
            tasks.append(task)
        
        # 相关性低的内容需要重新分类或更新标签
        if metrics.relevance_score < 0.4:
            task = self._create_optimization_task(
                knowledge_id=knowledge_id,
                action=OptimizationAction.ADD_TAGS,
                priority=4,
                reason="相关性分数低，需要改进分类和标签",
                proposed_changes={"action": "retag", "focus": "relevance_improvement"},
                estimated_impact=0.3
            )
            tasks.append(task)
        
        # 长期未使用的知识需要检查是否过时
        days_since_last_use = (datetime.now() - metrics.last_used).days
        if days_since_last_use > 90 and metrics.usage_count > 0:
            task = self._create_optimization_task(
                knowledge_id=knowledge_id,
                action=OptimizationAction.DEPRECATE,
                priority=3,
                reason=f"已 {days_since_last_use} 天未使用，可能已过时",
                proposed_changes={"action": "deprecate_check", "days_unused": days_since_last_use},
                estimated_impact=0.2
            )
            tasks.append(task)
        
        # 高质量内容需要提升优先级
        if metrics.quality_score > 0.8 and metrics.confidence_level > 0.7:
            task = self._create_optimization_task(
                knowledge_id=knowledge_id,
                action=OptimizationAction.UPDATE_PRIORITY,
                priority=5,
                reason="高质量内容，应提升推荐优先级",
                proposed_changes={"action": "boost_priority", "new_weight": 1.2},
                estimated_impact=0.4
            )
            tasks.append(task)
        
        return tasks
    
    def _create_optimization_task(self,
                                 knowledge_id: str,
                                 action: OptimizationAction,
                                 priority: int,
                                 reason: str,
                                 proposed_changes: Dict[str, Any],
                                 estimated_impact: float) -> OptimizationTask:
        """创建优化任务"""
        task_id = f"opt_{knowledge_id}_{action.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return OptimizationTask(
            task_id=task_id,
            knowledge_id=knowledge_id,
            action=action,
            priority=priority,
            reason=reason,
            proposed_changes=proposed_changes,
            estimated_impact=estimated_impact,
            status=OptimizationStatus.PENDING,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            metadata={"auto_generated": True}
        )
    
    async def execute_optimization_task(self, task_id: str) -> OptimizationResult:
        """执行优化任务"""
        if task_id not in self.optimization_tasks:
            raise ValueError(f"优化任务不存在: {task_id}")
        
        task = self.optimization_tasks[task_id]
        task.status = OptimizationStatus.IN_PROGRESS
        task.updated_at = datetime.now()
        
        start_time = datetime.now()
        errors = []
        changes_applied = {}
        
        try:
            # 根据任务类型执行相应操作
            if task.action == OptimizationAction.UPDATE_CONTENT:
                changes_applied = await self._execute_content_update(task)
            elif task.action == OptimizationAction.REMOVE_CONTENT:
                changes_applied = await self._execute_content_removal(task)
            elif task.action == OptimizationAction.ADD_TAGS:
                changes_applied = await self._execute_tag_update(task)
            elif task.action == OptimizationAction.UPDATE_PRIORITY:
                changes_applied = await self._execute_priority_update(task)
            elif task.action == OptimizationAction.DEPRECATE:
                changes_applied = await self._execute_deprecation(task)
            else:
                errors.append(f"不支持的优化动作: {task.action}")
            
            task.status = OptimizationStatus.COMPLETED if not errors else OptimizationStatus.FAILED
            
        except Exception as e:
            logger.error(f"执行优化任务失败 {task_id}: {e}")
            errors.append(str(e))
            task.status = OptimizationStatus.FAILED
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        result = OptimizationResult(
            task_id=task_id,
            success=len(errors) == 0,
            changes_applied=changes_applied,
            impact_measured=task.estimated_impact if len(errors) == 0 else 0.0,
            execution_time=execution_time,
            errors=errors,
            metadata={"completed_at": datetime.now().isoformat()}
        )
        
        self.optimization_results[task_id] = result
        task.updated_at = datetime.now()
        
        logger.info(f"优化任务执行完成: {task_id}, 成功: {result.success}")
        return result
    
    async def _execute_content_update(self, task: OptimizationTask) -> Dict[str, Any]:
        """执行内容更新"""
        # 这里应该调用实际的知识库更新API
        # 目前返回模拟结果
        return {
            "action": "content_updated",
            "knowledge_id": task.knowledge_id,
            "changes": task.proposed_changes,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _execute_content_removal(self, task: OptimizationTask) -> Dict[str, Any]:
        """执行内容移除"""
        # 这里应该调用实际的知识库删除API
        return {
            "action": "content_removed",
            "knowledge_id": task.knowledge_id,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _execute_tag_update(self, task: OptimizationTask) -> Dict[str, Any]:
        """执行标签更新"""
        # 这里应该调用实际的标签更新API
        return {
            "action": "tags_updated",
            "knowledge_id": task.knowledge_id,
            "new_tags": task.proposed_changes.get("new_tags", []),
            "timestamp": datetime.now().isoformat()
        }
    
    async def _execute_priority_update(self, task: OptimizationTask) -> Dict[str, Any]:
        """执行优先级更新"""
        # 这里应该调用实际的优先级更新API
        return {
            "action": "priority_updated",
            "knowledge_id": task.knowledge_id,
            "new_priority": task.proposed_changes.get("new_weight", 1.0),
            "timestamp": datetime.now().isoformat()
        }
    
    async def _execute_deprecation(self, task: OptimizationTask) -> Dict[str, Any]:
        """执行废弃操作"""
        # 这里应该调用实际的废弃API
        return {
            "action": "deprecated",
            "knowledge_id": task.knowledge_id,
            "timestamp": datetime.now().isoformat()
        }


class KnowledgeOptimizationService:
    """知识库优化服务"""
    
    def __init__(self):
        self.feedback_collector = KnowledgeFeedbackCollector()
        self.metrics_calculator = KnowledgeMetricsCalculator(self.feedback_collector)
        self.optimizer = KnowledgeOptimizer(self.feedback_collector, self.metrics_calculator)
        
    async def submit_feedback(self,
                            knowledge_id: str,
                            session_id: str,
                            user_id: str,
                            feedback_type: str,
                            rating: float,
                            comment: str = "",
                            context: Dict[str, Any] = None) -> str:
        """提交知识反馈"""
        feedback_type_enum = FeedbackType(feedback_type)
        return await self.feedback_collector.collect_explicit_feedback(
            knowledge_id=knowledge_id,
            session_id=session_id,
            user_id=user_id,
            feedback_type=feedback_type_enum,
            rating=rating,
            comment=comment,
            context=context
        )
    
    async def record_usage(self,
                          knowledge_id: str,
                          session_id: str,
                          user_id: str,
                          usage_context: Dict[str, Any]) -> str:
        """记录知识使用情况"""
        return await self.feedback_collector.collect_implicit_feedback(
            knowledge_id=knowledge_id,
            session_id=session_id,
            user_id=user_id,
            usage_context=usage_context
        )
    
    async def get_knowledge_metrics(self, knowledge_id: str) -> Dict[str, Any]:
        """获取知识指标"""
        metrics = await self.metrics_calculator.calculate_metrics(knowledge_id)
        return asdict(metrics)
    
    async def run_optimization_analysis(self, knowledge_ids: List[str] = None) -> List[Dict[str, Any]]:
        """运行优化分析"""
        tasks = await self.optimizer.analyze_optimization_needs(knowledge_ids)
        return [asdict(task) for task in tasks]
    
    async def execute_optimization(self, task_id: str) -> Dict[str, Any]:
        """执行优化任务"""
        result = await self.optimizer.execute_optimization_task(task_id)
        return asdict(result)
    
    async def get_optimization_summary(self) -> Dict[str, Any]:
        """获取优化汇总"""
        total_tasks = len(self.optimizer.optimization_tasks)
        completed_tasks = len([t for t in self.optimizer.optimization_tasks.values() 
                              if t.status == OptimizationStatus.COMPLETED])
        failed_tasks = len([t for t in self.optimizer.optimization_tasks.values() 
                           if t.status == OptimizationStatus.FAILED])
        
        total_impact = sum([r.impact_measured for r in self.optimizer.optimization_results.values() 
                           if r.success])
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "success_rate": completed_tasks / total_tasks if total_tasks > 0 else 0,
            "total_impact": total_impact,
            "average_impact": total_impact / completed_tasks if completed_tasks > 0 else 0,
            "knowledge_count": len(self.feedback_collector.knowledge_feedbacks),
            "total_feedbacks": len(self.feedback_collector.feedbacks),
            "last_analysis": datetime.now().isoformat()
        }


# 导出主要类
__all__ = [
    'KnowledgeOptimizationService',
    'KnowledgeFeedbackCollector',
    'KnowledgeMetricsCalculator',
    'KnowledgeOptimizer',
    'KnowledgeFeedback',
    'KnowledgeMetrics',
    'OptimizationTask',
    'OptimizationResult',
    'FeedbackType',
    'OptimizationAction',
    'OptimizationStatus'
]