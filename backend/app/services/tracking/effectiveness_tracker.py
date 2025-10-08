"""
处置效果长期跟踪验证系统（简化版）

该模块实现对处置效果的长期跟踪和验证功能
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import statistics

logger = logging.getLogger(__name__)


class TrackingStatus(Enum):
    """跟踪状态枚举"""
    ACTIVE = "active"
    COMPLETED = "completed"
    SUSPENDED = "suspended"
    FAILED = "failed"


class EffectivenessTrend(Enum):
    """效果趋势枚举"""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"
    UNKNOWN = "unknown"


@dataclass
class EffectivenessMetric:
    """效果指标定义"""
    metric_id: str
    metric_name: str
    description: str
    target_value: float
    acceptable_range: tuple
    weight: float


@dataclass
class TrackingPlan:
    """跟踪计划"""
    tracking_id: str
    session_id: str
    problem_description: str
    solution_applied: str
    start_time: datetime
    planned_end_time: datetime
    tracking_metrics: List[str]
    status: TrackingStatus
    baseline_values: Dict[str, float]


@dataclass
class EffectivenessMeasurement:
    """效果测量"""
    measurement_id: str
    tracking_id: str
    metric_id: str
    measured_value: float
    measurement_time: datetime
    data_source: str


@dataclass
class EffectivenessAssessment:
    """效果评估"""
    assessment_id: str
    tracking_id: str
    assessment_time: datetime
    overall_effectiveness: float
    metric_scores: Dict[str, float]
    trend_analysis: Dict[str, EffectivenessTrend]
    insights: List[str]
    recommendations: List[str]


class EffectivenessTrackingService:
    """效果跟踪服务"""
    
    def __init__(self):
        self.tracking_plans = {}
        self.measurements = {}
        self.assessments = {}
        self.default_metrics = self._create_default_metrics()
        
    def _create_default_metrics(self) -> Dict[str, EffectivenessMetric]:
        """创建默认指标"""
        return {
            "system_availability": EffectivenessMetric(
                metric_id="system_availability",
                metric_name="系统可用性",
                description="系统正常运行时间百分比",
                target_value=99.9,
                acceptable_range=(99.0, 100.0),
                weight=0.3
            ),
            "avg_response_time": EffectivenessMetric(
                metric_id="avg_response_time",
                metric_name="平均响应时间",
                description="系统平均响应时间(ms)",
                target_value=500.0,
                acceptable_range=(0.0, 1000.0),
                weight=0.2
            ),
            "error_rate": EffectivenessMetric(
                metric_id="error_rate",
                metric_name="错误率",
                description="系统错误发生率(%)",
                target_value=0.1,
                acceptable_range=(0.0, 1.0),
                weight=0.25
            ),
            "user_satisfaction": EffectivenessMetric(
                metric_id="user_satisfaction",
                metric_name="用户满意度",
                description="用户满意度评分(1-5)",
                target_value=4.5,
                acceptable_range=(3.0, 5.0),
                weight=0.15
            ),
            "problem_recurrence": EffectivenessMetric(
                metric_id="problem_recurrence",
                metric_name="问题复现率",
                description="相同问题再次发生的比率(%)",
                target_value=5.0,
                acceptable_range=(0.0, 10.0),
                weight=0.1
            )
        }
    
    async def start_tracking(self,
                           session_id: str,
                           problem_description: str,
                           solution_applied: str,
                           tracking_duration_days: int = 30,
                           metric_ids: List[str] = None) -> str:
        """开始跟踪"""
        tracking_id = f"track_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if not metric_ids:
            metric_ids = list(self.default_metrics.keys())
        
        # 建立基线
        baseline_values = {}
        for metric_id in metric_ids:
            metric = self.default_metrics.get(metric_id)
            if metric:
                baseline_values[metric_id] = metric.target_value
        
        tracking_plan = TrackingPlan(
            tracking_id=tracking_id,
            session_id=session_id,
            problem_description=problem_description,
            solution_applied=solution_applied,
            start_time=datetime.now(),
            planned_end_time=datetime.now() + timedelta(days=tracking_duration_days),
            tracking_metrics=metric_ids,
            status=TrackingStatus.ACTIVE,
            baseline_values=baseline_values
        )
        
        self.tracking_plans[tracking_id] = tracking_plan
        self.measurements[tracking_id] = []
        
        logger.info(f"开始效果跟踪: {tracking_id}")
        return tracking_id
    
    async def record_metric_value(self,
                                tracking_id: str,
                                metric_id: str,
                                value: float,
                                data_source: str = "manual") -> str:
        """记录指标值"""
        if tracking_id not in self.tracking_plans:
            raise ValueError(f"跟踪计划不存在: {tracking_id}")
        
        measurement_id = f"measure_{tracking_id}_{metric_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        measurement = EffectivenessMeasurement(
            measurement_id=measurement_id,
            tracking_id=tracking_id,
            metric_id=metric_id,
            measured_value=value,
            measurement_time=datetime.now(),
            data_source=data_source
        )
        
        self.measurements[tracking_id].append(measurement)
        
        logger.debug(f"记录指标值: {metric_id} = {value}")
        return measurement_id
    
    async def assess_effectiveness(self, tracking_id: str) -> Dict[str, Any]:
        """评估效果"""
        if tracking_id not in self.tracking_plans:
            raise ValueError(f"跟踪计划不存在: {tracking_id}")
        
        tracking_plan = self.tracking_plans[tracking_id]
        measurements = self.measurements.get(tracking_id, [])
        
        # 按指标分组
        metric_measurements = {}
        for measurement in measurements:
            if measurement.metric_id not in metric_measurements:
                metric_measurements[measurement.metric_id] = []
            metric_measurements[measurement.metric_id].append(measurement)
        
        # 计算各指标得分
        metric_scores = {}
        trend_analysis = {}
        
        for metric_id in tracking_plan.tracking_metrics:
            if metric_id in metric_measurements:
                measurements_list = metric_measurements[metric_id]
                current_value = statistics.mean([m.measured_value for m in measurements_list[-3:]])  # 最近3次平均
                
                metric = self.default_metrics.get(metric_id)
                if metric:
                    # 计算得分
                    if metric_id in ["system_availability", "user_satisfaction"]:
                        score = min(1.0, current_value / metric.target_value)
                    else:
                        score = max(0.0, 1.0 - max(0, current_value - metric.target_value) / metric.target_value)
                    
                    metric_scores[metric_id] = score
                    
                    # 分析趋势
                    if len(measurements_list) >= 2:
                        recent_avg = statistics.mean([m.measured_value for m in measurements_list[-2:]])
                        earlier_avg = statistics.mean([m.measured_value for m in measurements_list[:-2]]) if len(measurements_list) > 2 else recent_avg
                        
                        if abs(recent_avg - earlier_avg) < metric.target_value * 0.05:
                            trend_analysis[metric_id] = EffectivenessTrend.STABLE
                        elif metric_id in ["system_availability", "user_satisfaction"]:
                            trend_analysis[metric_id] = EffectivenessTrend.IMPROVING if recent_avg > earlier_avg else EffectivenessTrend.DECLINING
                        else:
                            trend_analysis[metric_id] = EffectivenessTrend.IMPROVING if recent_avg < earlier_avg else EffectivenessTrend.DECLINING
                    else:
                        trend_analysis[metric_id] = EffectivenessTrend.UNKNOWN
        
        # 计算总体效果
        if metric_scores:
            total_weight = sum(self.default_metrics[mid].weight for mid in metric_scores.keys() if mid in self.default_metrics)
            weighted_sum = sum(score * self.default_metrics[mid].weight for mid, score in metric_scores.items() if mid in self.default_metrics)
            overall_effectiveness = weighted_sum / total_weight if total_weight > 0 else 0.5
        else:
            overall_effectiveness = 0.5
        
        # 生成洞察和建议
        insights = self._generate_insights(metric_scores, trend_analysis)
        recommendations = self._generate_recommendations(metric_scores, trend_analysis)
        
        assessment = EffectivenessAssessment(
            assessment_id=f"assess_{tracking_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            tracking_id=tracking_id,
            assessment_time=datetime.now(),
            overall_effectiveness=overall_effectiveness,
            metric_scores=metric_scores,
            trend_analysis=trend_analysis,
            insights=insights,
            recommendations=recommendations
        )
        
        self.assessments[tracking_id] = assessment
        
        logger.info(f"完成效果评估: {tracking_id}, 总体效果: {overall_effectiveness:.2%}")
        return asdict(assessment)
    
    def _generate_insights(self, metric_scores: Dict[str, float], trend_analysis: Dict[str, EffectivenessTrend]) -> List[str]:
        """生成洞察"""
        insights = []
        
        if metric_scores:
            avg_score = statistics.mean(metric_scores.values())
            if avg_score >= 0.8:
                insights.append("处置效果显著，各项指标表现优秀")
            elif avg_score >= 0.6:
                insights.append("处置效果良好，大部分指标有所改善")
            else:
                insights.append("处置效果有待提升，需要进一步优化")
        
        improving_count = sum(1 for trend in trend_analysis.values() if trend == EffectivenessTrend.IMPROVING)
        if improving_count > len(trend_analysis) / 2:
            insights.append("多数指标呈现改善趋势")
        
        return insights
    
    def _generate_recommendations(self, metric_scores: Dict[str, float], trend_analysis: Dict[str, EffectivenessTrend]) -> List[str]:
        """生成建议"""
        recommendations = []
        
        for metric_id, score in metric_scores.items():
            if score < 0.4:
                metric_name = self.default_metrics.get(metric_id, {}).metric_name or metric_id
                recommendations.append(f"建议重点关注{metric_name}指标的改善")
        
        declining_metrics = [mid for mid, trend in trend_analysis.items() if trend == EffectivenessTrend.DECLINING]
        if declining_metrics:
            recommendations.append("建议分析下降趋势的原因并制定应对措施")
        
        if not recommendations:
            recommendations.append("继续监控各项指标，保持当前处置效果")
        
        return recommendations
    
    async def get_tracking_summary(self, tracking_id: str) -> Dict[str, Any]:
        """获取跟踪汇总"""
        if tracking_id not in self.tracking_plans:
            raise ValueError(f"跟踪计划不存在: {tracking_id}")
        
        tracking_plan = self.tracking_plans[tracking_id]
        measurements = self.measurements.get(tracking_id, [])
        assessment = self.assessments.get(tracking_id)
        
        return {
            "tracking_plan": asdict(tracking_plan),
            "measurement_count": len(measurements),
            "latest_assessment": asdict(assessment) if assessment else None,
            "tracking_progress": {
                "days_elapsed": (datetime.now() - tracking_plan.start_time).days,
                "days_remaining": max(0, (tracking_plan.planned_end_time - datetime.now()).days),
                "completion_percentage": min(100, (datetime.now() - tracking_plan.start_time).days / 
                                           (tracking_plan.planned_end_time - tracking_plan.start_time).days * 100)
            }
        }


# 导出主要类
__all__ = [
    'EffectivenessTrackingService',
    'TrackingPlan',
    'EffectivenessMeasurement',
    'EffectivenessAssessment',
    'EffectivenessMetric',
    'TrackingStatus',
    'EffectivenessTrend'
]