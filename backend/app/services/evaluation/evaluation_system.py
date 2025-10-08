"""
多维度用户评价体系

该模块实现多维度用户评价功能，包括：
1. 评价指标体系设计
2. 评价数据收集和存储
3. 评价结果分析和展示
4. 评价趋势跟踪
5. 满意度预测模型
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import numpy as np
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


class EvaluationDimension(Enum):
    """评价维度枚举"""
    OVERALL_SATISFACTION = "overall_satisfaction"      # 整体满意度
    DIAGNOSIS_ACCURACY = "diagnosis_accuracy"          # 诊断准确性
    SOLUTION_EFFECTIVENESS = "solution_effectiveness"  # 解决方案有效性
    RESPONSE_TIME = "response_time"                    # 响应时间
    KNOWLEDGE_QUALITY = "knowledge_quality"           # 知识库质量
    INTERFACE_USABILITY = "interface_usability"       # 接口易用性
    SYSTEM_RELIABILITY = "system_reliability"         # 系统可靠性
    SUPPORT_QUALITY = "support_quality"               # 支持质量


class EvaluationMethod(Enum):
    """评价方法枚举"""
    LIKERT_SCALE = "likert_scale"         # 李克特量表（1-5分）
    NPS_SCORE = "nps_score"               # 净推荐值（0-10分）
    BINARY_CHOICE = "binary_choice"       # 二元选择（满意/不满意）
    PERCENTAGE = "percentage"             # 百分比评价（0-100%）
    CUSTOM_SCALE = "custom_scale"         # 自定义量表


class EvaluationStatus(Enum):
    """评价状态枚举"""
    PENDING = "pending"           # 待评价
    COMPLETED = "completed"       # 已完成
    EXPIRED = "expired"           # 已过期
    SKIPPED = "skipped"           # 已跳过


@dataclass
class EvaluationMetric:
    """评价指标定义"""
    metric_id: str
    dimension: EvaluationDimension
    metric_name: str
    description: str
    evaluation_method: EvaluationMethod
    scale_min: float
    scale_max: float
    weight: float
    is_required: bool
    metadata: Dict[str, Any]


@dataclass
class EvaluationQuestion:
    """评价问题"""
    question_id: str
    metric_id: str
    question_text: str
    question_type: str  # single_choice, multiple_choice, text, rating
    options: List[Dict[str, Any]]
    validation_rules: Dict[str, Any]
    order: int


@dataclass
class UserEvaluation:
    """用户评价"""
    evaluation_id: str
    session_id: str
    user_id: str
    submission_time: datetime
    evaluation_data: Dict[str, Any]  # metric_id -> score/value
    comments: Dict[str, str]  # dimension -> comment
    overall_score: float
    nps_score: Optional[int]
    status: EvaluationStatus
    metadata: Dict[str, Any]


@dataclass
class EvaluationSummary:
    """评价汇总"""
    period_start: datetime
    period_end: datetime
    total_evaluations: int
    average_scores: Dict[str, float]
    satisfaction_distribution: Dict[str, int]
    nps_score: float
    trends: Dict[str, List[float]]
    insights: List[str]
    metadata: Dict[str, Any]


class EvaluationMetricsManager:
    """评价指标管理器"""
    
    def __init__(self):
        self.metrics = {}
        self.questions = {}
        self.default_metrics = self._create_default_metrics()
        
    def _create_default_metrics(self) -> Dict[str, EvaluationMetric]:
        """创建默认评价指标"""
        metrics = {}
        
        # 整体满意度
        metrics["overall_satisfaction"] = EvaluationMetric(
            metric_id="overall_satisfaction",
            dimension=EvaluationDimension.OVERALL_SATISFACTION,
            metric_name="整体满意度",
            description="对本次服务的整体满意程度",
            evaluation_method=EvaluationMethod.LIKERT_SCALE,
            scale_min=1.0,
            scale_max=5.0,
            weight=0.3,
            is_required=True,
            metadata={"display_order": 1}
        )
        
        # 诊断准确性
        metrics["diagnosis_accuracy"] = EvaluationMetric(
            metric_id="diagnosis_accuracy",
            dimension=EvaluationDimension.DIAGNOSIS_ACCURACY,
            metric_name="诊断准确性",
            description="系统诊断结果的准确程度",
            evaluation_method=EvaluationMethod.LIKERT_SCALE,
            scale_min=1.0,
            scale_max=5.0,
            weight=0.25,
            is_required=True,
            metadata={"display_order": 2}
        )
        
        # 解决方案有效性
        metrics["solution_effectiveness"] = EvaluationMetric(
            metric_id="solution_effectiveness",
            dimension=EvaluationDimension.SOLUTION_EFFECTIVENESS,
            metric_name="解决方案有效性",
            description="提供的解决方案是否有效解决了问题",
            evaluation_method=EvaluationMethod.LIKERT_SCALE,
            scale_min=1.0,
            scale_max=5.0,
            weight=0.25,
            is_required=True,
            metadata={"display_order": 3}
        )
        
        # 响应时间满意度
        metrics["response_time"] = EvaluationMetric(
            metric_id="response_time",
            dimension=EvaluationDimension.RESPONSE_TIME,
            metric_name="响应时间",
            description="系统响应速度是否满足期望",
            evaluation_method=EvaluationMethod.LIKERT_SCALE,
            scale_min=1.0,
            scale_max=5.0,
            weight=0.1,
            is_required=False,
            metadata={"display_order": 4}
        )
        
        # 知识库质量
        metrics["knowledge_quality"] = EvaluationMetric(
            metric_id="knowledge_quality",
            dimension=EvaluationDimension.KNOWLEDGE_QUALITY,
            metric_name="知识库质量",
            description="知识库内容的相关性和有用性",
            evaluation_method=EvaluationMethod.LIKERT_SCALE,
            scale_min=1.0,
            scale_max=5.0,
            weight=0.1,
            is_required=False,
            metadata={"display_order": 5}
        )
        
        # NPS评分
        metrics["nps_recommendation"] = EvaluationMetric(
            metric_id="nps_recommendation",
            dimension=EvaluationDimension.OVERALL_SATISFACTION,
            metric_name="推荐指数",
            description="您向同事推荐此系统的可能性（0-10分）",
            evaluation_method=EvaluationMethod.NPS_SCORE,
            scale_min=0.0,
            scale_max=10.0,
            weight=0.0,  # NPS单独计算
            is_required=True,
            metadata={"display_order": 6}
        )
        
        return metrics
    
    def get_metric(self, metric_id: str) -> Optional[EvaluationMetric]:
        """获取评价指标"""
        return self.metrics.get(metric_id) or self.default_metrics.get(metric_id)
    
    def get_all_metrics(self) -> List[EvaluationMetric]:
        """获取所有评价指标"""
        all_metrics = {**self.default_metrics, **self.metrics}
        return list(all_metrics.values())
    
    def add_custom_metric(self, metric: EvaluationMetric):
        """添加自定义评价指标"""
        self.metrics[metric.metric_id] = metric
    
    def create_evaluation_questions(self) -> List[EvaluationQuestion]:
        """创建评价问题"""
        questions = []
        metrics = self.get_all_metrics()
        metrics.sort(key=lambda x: x.metadata.get("display_order", 999))
        
        for metric in metrics:
            if metric.evaluation_method == EvaluationMethod.LIKERT_SCALE:
                questions.append(self._create_likert_question(metric))
            elif metric.evaluation_method == EvaluationMethod.NPS_SCORE:
                questions.append(self._create_nps_question(metric))
            elif metric.evaluation_method == EvaluationMethod.BINARY_CHOICE:
                questions.append(self._create_binary_question(metric))
            elif metric.evaluation_method == EvaluationMethod.PERCENTAGE:
                questions.append(self._create_percentage_question(metric))
        
        return questions
    
    def _create_likert_question(self, metric: EvaluationMetric) -> EvaluationQuestion:
        """创建李克特量表问题"""
        options = [
            {"value": 1, "label": "非常不满意", "description": ""},
            {"value": 2, "label": "不满意", "description": ""},
            {"value": 3, "label": "一般", "description": ""},
            {"value": 4, "label": "满意", "description": ""},
            {"value": 5, "label": "非常满意", "description": ""}
        ]
        
        return EvaluationQuestion(
            question_id=f"q_{metric.metric_id}",
            metric_id=metric.metric_id,
            question_text=f"请评价{metric.metric_name}：{metric.description}",
            question_type="single_choice",
            options=options,
            validation_rules={"required": metric.is_required, "min": 1, "max": 5},
            order=metric.metadata.get("display_order", 999)
        )
    
    def _create_nps_question(self, metric: EvaluationMetric) -> EvaluationQuestion:
        """创建NPS问题"""
        options = [{"value": i, "label": str(i)} for i in range(11)]
        
        return EvaluationQuestion(
            question_id=f"q_{metric.metric_id}",
            metric_id=metric.metric_id,
            question_text=metric.description,
            question_type="rating",
            options=options,
            validation_rules={"required": metric.is_required, "min": 0, "max": 10},
            order=metric.metadata.get("display_order", 999)
        )


class EvaluationCollector:
    """评价数据收集器"""
    
    def __init__(self, metrics_manager: EvaluationMetricsManager):
        self.metrics_manager = metrics_manager
        self.evaluations = {}  # evaluation_id -> UserEvaluation
        self.session_evaluations = defaultdict(list)  # session_id -> [evaluation_ids]
        
    async def create_evaluation_request(self, session_id: str, user_id: str) -> str:
        """创建评价请求"""
        evaluation_id = f"eval_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        evaluation = UserEvaluation(
            evaluation_id=evaluation_id,
            session_id=session_id,
            user_id=user_id,
            submission_time=datetime.now(),
            evaluation_data={},
            comments={},
            overall_score=0.0,
            nps_score=None,
            status=EvaluationStatus.PENDING,
            metadata={"created_at": datetime.now().isoformat()}
        )
        
        self.evaluations[evaluation_id] = evaluation
        self.session_evaluations[session_id].append(evaluation_id)
        
        logger.info(f"创建评价请求: {evaluation_id} for session {session_id}")
        return evaluation_id
    
    async def submit_evaluation(self, 
                               evaluation_id: str,
                               evaluation_data: Dict[str, Any],
                               comments: Dict[str, str] = None) -> bool:
        """提交评价数据"""
        if evaluation_id not in self.evaluations:
            logger.error(f"评价不存在: {evaluation_id}")
            return False
        
        evaluation = self.evaluations[evaluation_id]
        if evaluation.status != EvaluationStatus.PENDING:
            logger.error(f"评价状态错误: {evaluation_id} - {evaluation.status}")
            return False
        
        try:
            # 验证评价数据
            if not self._validate_evaluation_data(evaluation_data):
                logger.error(f"评价数据验证失败: {evaluation_id}")
                return False
            
            # 更新评价数据
            evaluation.evaluation_data = evaluation_data
            evaluation.comments = comments or {}
            evaluation.submission_time = datetime.now()
            evaluation.status = EvaluationStatus.COMPLETED
            
            # 计算综合得分
            evaluation.overall_score = self._calculate_overall_score(evaluation_data)
            
            # 提取NPS得分
            if "nps_recommendation" in evaluation_data:
                evaluation.nps_score = int(evaluation_data["nps_recommendation"])
            
            evaluation.metadata["completed_at"] = datetime.now().isoformat()
            
            logger.info(f"评价提交成功: {evaluation_id}, 综合得分: {evaluation.overall_score:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"提交评价失败 {evaluation_id}: {e}")
            return False
    
    def _validate_evaluation_data(self, evaluation_data: Dict[str, Any]) -> bool:
        """验证评价数据"""
        metrics = self.metrics_manager.get_all_metrics()
        
        for metric in metrics:
            if metric.is_required and metric.metric_id not in evaluation_data:
                logger.error(f"缺少必需的评价指标: {metric.metric_id}")
                return False
            
            if metric.metric_id in evaluation_data:
                value = evaluation_data[metric.metric_id]
                if not isinstance(value, (int, float)):
                    logger.error(f"评价数据类型错误: {metric.metric_id} - {type(value)}")
                    return False
                
                if not (metric.scale_min <= value <= metric.scale_max):
                    logger.error(f"评价数据超出范围: {metric.metric_id} - {value}")
                    return False
        
        return True
    
    def _calculate_overall_score(self, evaluation_data: Dict[str, Any]) -> float:
        """计算综合得分"""
        metrics = self.metrics_manager.get_all_metrics()
        weighted_sum = 0.0
        total_weight = 0.0
        
        for metric in metrics:
            if metric.metric_id in evaluation_data and metric.weight > 0:
                # 归一化到0-1范围
                normalized_score = (evaluation_data[metric.metric_id] - metric.scale_min) / (metric.scale_max - metric.scale_min)
                weighted_sum += normalized_score * metric.weight
                total_weight += metric.weight
        
        if total_weight > 0:
            return (weighted_sum / total_weight) * 5.0  # 转换为5分制
        else:
            return 0.0


class EvaluationService:
    """评价服务主类"""
    
    def __init__(self):
        self.metrics_manager = EvaluationMetricsManager()
        self.collector = EvaluationCollector(self.metrics_manager)
        
    async def create_evaluation_form(self, session_id: str, user_id: str) -> Dict[str, Any]:
        """创建评价表单"""
        evaluation_id = await self.collector.create_evaluation_request(session_id, user_id)
        questions = self.metrics_manager.create_evaluation_questions()
        
        return {
            "evaluation_id": evaluation_id,
            "session_id": session_id,
            "questions": [asdict(q) for q in questions],
            "instructions": "请根据您的实际体验对以下方面进行评价",
            "estimated_time": "2-3分钟"
        }
    
    async def submit_evaluation_form(self, 
                                   evaluation_id: str,
                                   form_data: Dict[str, Any]) -> Dict[str, Any]:
        """提交评价表单"""
        # 提取评价数据和评论
        evaluation_data = {}
        comments = {}
        
        for key, value in form_data.items():
            if key.startswith("comment_"):
                dimension = key.replace("comment_", "")
                comments[dimension] = value
            else:
                evaluation_data[key] = value
        
        success = await self.collector.submit_evaluation(evaluation_id, evaluation_data, comments)
        
        if success:
            evaluation = self.collector.get_evaluation(evaluation_id)
            return {
                "status": "success",
                "message": "评价提交成功",
                "evaluation_id": evaluation_id,
                "overall_score": evaluation.overall_score,
                "nps_score": evaluation.nps_score
            }
        else:
            return {
                "status": "error",
                "message": "评价提交失败",
                "evaluation_id": evaluation_id
            }


# 导出主要类
__all__ = [
    'EvaluationService',
    'EvaluationMetricsManager',
    'EvaluationCollector',
    'UserEvaluation',
    'EvaluationSummary',
    'EvaluationMetric',
    'EvaluationDimension',
    'EvaluationMethod',
    'EvaluationStatus'
]