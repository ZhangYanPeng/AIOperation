"""
处置报告自动生成机制

该模块实现完整的处置报告自动生成功能，包括：
1. 报告模板管理
2. 数据收集和整理
3. 报告内容生成
4. 多格式输出支持
5. 报告质量评估
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import aiofiles
import asyncio
from jinja2 import Environment, FileSystemLoader, Template
import markdown
from weasyprint import HTML, CSS
import pandas as pd
from collections import defaultdict

logger = logging.getLogger(__name__)


class ReportType(Enum):
    """报告类型枚举"""
    DIAGNOSIS = "diagnosis"         # 诊断报告
    EXECUTION = "execution"         # 执行报告
    SUMMARY = "summary"             # 汇总报告
    INCIDENT = "incident"           # 事件报告
    PERFORMANCE = "performance"     # 性能报告
    MAINTENANCE = "maintenance"     # 维护报告


class ReportFormat(Enum):
    """报告格式枚举"""
    HTML = "html"
    PDF = "pdf"
    MARKDOWN = "markdown"
    JSON = "json"
    EXCEL = "excel"
    WORD = "word"


class ReportStatus(Enum):
    """报告状态枚举"""
    PENDING = "pending"         # 待生成
    GENERATING = "generating"   # 生成中
    COMPLETED = "completed"     # 已完成
    FAILED = "failed"           # 生成失败
    ARCHIVED = "archived"       # 已归档


@dataclass
class ReportSection:
    """报告节"""
    section_id: str
    title: str
    content: str
    section_type: str
    order: int
    metadata: Dict[str, Any]


@dataclass
class ReportData:
    """报告数据"""
    session_id: str
    report_type: ReportType
    start_time: datetime
    end_time: datetime
    problem_description: str
    diagnosis_results: List[Dict[str, Any]]
    execution_actions: List[Dict[str, Any]]
    knowledge_references: List[Dict[str, Any]]
    performance_metrics: Dict[str, Any]
    user_feedback: Optional[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class ReportTemplate:
    """报告模板"""
    template_id: str
    template_name: str
    report_type: ReportType
    template_content: str
    css_styles: str
    javascript: str
    supported_formats: List[ReportFormat]
    variables: List[str]
    metadata: Dict[str, Any]


@dataclass
class ReportRequest:
    """报告生成请求"""
    request_id: str
    session_id: str
    report_type: ReportType
    output_formats: List[ReportFormat]
    template_id: Optional[str]
    custom_sections: List[ReportSection]
    include_attachments: bool
    delivery_options: Dict[str, Any]
    metadata: Dict[str, Any]


class ReportTemplateManager:
    """报告模板管理器"""
    
    def __init__(self, templates_dir: str = "./templates/reports"):
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.jinja_env = Environment(loader=FileSystemLoader(str(self.templates_dir)))
        self.templates_cache = {}
        
    async def load_template(self, template_id: str) -> Optional[ReportTemplate]:
        """加载报告模板"""
        if template_id in self.templates_cache:
            return self.templates_cache[template_id]
        
        template_file = self.templates_dir / f"{template_id}.json"
        if not template_file.exists():
            logger.warning(f"模板文件不存在: {template_file}")
            return None
        
        try:
            async with aiofiles.open(template_file, 'r', encoding='utf-8') as f:
                template_data = json.loads(await f.read())
            
            template = ReportTemplate(
                template_id=template_data["template_id"],
                template_name=template_data["template_name"],
                report_type=ReportType(template_data["report_type"]),
                template_content=template_data["template_content"],
                css_styles=template_data.get("css_styles", ""),
                javascript=template_data.get("javascript", ""),
                supported_formats=[ReportFormat(fmt) for fmt in template_data.get("supported_formats", [])],
                variables=template_data.get("variables", []),
                metadata=template_data.get("metadata", {})
            )
            
            self.templates_cache[template_id] = template
            return template
            
        except Exception as e:
            logger.error(f"加载模板失败 {template_id}: {e}")
            return None
    
    async def save_template(self, template: ReportTemplate):
        """保存报告模板"""
        template_file = self.templates_dir / f"{template.template_id}.json"
        
        template_data = {
            "template_id": template.template_id,
            "template_name": template.template_name,
            "report_type": template.report_type.value,
            "template_content": template.template_content,
            "css_styles": template.css_styles,
            "javascript": template.javascript,
            "supported_formats": [fmt.value for fmt in template.supported_formats],
            "variables": template.variables,
            "metadata": template.metadata
        }
        
        try:
            async with aiofiles.open(template_file, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(template_data, ensure_ascii=False, indent=2))
            
            self.templates_cache[template.template_id] = template
            logger.info(f"模板保存成功: {template.template_id}")
            
        except Exception as e:
            logger.error(f"保存模板失败 {template.template_id}: {e}")
            raise
    
    async def get_default_template(self, report_type: ReportType) -> ReportTemplate:
        """获取默认模板"""
        default_templates = {
            ReportType.DIAGNOSIS: await self._create_diagnosis_template(),
            ReportType.EXECUTION: await self._create_execution_template(),
            ReportType.SUMMARY: await self._create_summary_template(),
            ReportType.INCIDENT: await self._create_incident_template(),
            ReportType.PERFORMANCE: await self._create_performance_template(),
            ReportType.MAINTENANCE: await self._create_maintenance_template(),
        }
        
        return default_templates.get(report_type, await self._create_generic_template())
    
    async def _create_diagnosis_template(self) -> ReportTemplate:
        """创建诊断报告模板"""
        template_content = """
# 智能运维诊断报告

## 基本信息
- **会话ID**: {{ session_id }}
- **报告生成时间**: {{ generation_time }}
- **诊断时间**: {{ start_time }} - {{ end_time }}
- **问题描述**: {{ problem_description }}

## 诊断结果

### 故障症状
{% for symptom in symptoms %}
- **{{ symptom.type }}**: {{ symptom.description }}
  - 严重程度: {{ symptom.severity }}
  - 影响范围: {{ symptom.impact }}
{% endfor %}

### 根因分析
{% for cause in root_causes %}
#### {{ cause.title }}
- **置信度**: {{ cause.confidence }}%
- **分析过程**: {{ cause.analysis }}
- **支撑证据**: 
{% for evidence in cause.evidence %}
  - {{ evidence }}
{% endfor %}
{% endfor %}

### 解决方案
{% for solution in solutions %}
#### {{ solution.title }}
- **优先级**: {{ solution.priority }}
- **预估耗时**: {{ solution.estimated_time }}
- **风险评估**: {{ solution.risk_level }}
- **实施步骤**:
{% for step in solution.steps %}
  {{ loop.index }}. {{ step }}
{% endfor %}
{% endfor %}

## 知识库引用
{% for reference in knowledge_references %}
- [{{ reference.title }}]({{ reference.url }}) - {{ reference.relevance }}%
{% endfor %}

## 性能指标
- **诊断耗时**: {{ diagnosis_duration }}秒
- **智能体协作次数**: {{ agent_interactions }}
- **知识库查询次数**: {{ knowledge_queries }}

## 建议
{{ recommendations }}

---
*本报告由智能运维系统自动生成*
        """
        
        return ReportTemplate(
            template_id="diagnosis_default",
            template_name="默认诊断报告模板",
            report_type=ReportType.DIAGNOSIS,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF, ReportFormat.MARKDOWN],
            variables=["session_id", "generation_time", "start_time", "end_time", 
                      "problem_description", "symptoms", "root_causes", "solutions",
                      "knowledge_references", "diagnosis_duration", "agent_interactions",
                      "knowledge_queries", "recommendations"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_execution_template(self) -> ReportTemplate:
        """创建执行报告模板"""
        template_content = """
# 智能运维执行报告

## 基本信息
- **会话ID**: {{ session_id }}
- **报告生成时间**: {{ generation_time }}
- **执行时间**: {{ start_time }} - {{ end_time }}
- **执行总耗时**: {{ total_duration }}

## 执行概览
- **总操作数**: {{ total_actions }}
- **成功操作**: {{ successful_actions }}
- **失败操作**: {{ failed_actions }}
- **跳过操作**: {{ skipped_actions }}
- **成功率**: {{ success_rate }}%

## 详细执行记录

{% for action in execution_actions %}
### {{ loop.index }}. {{ action.title }}
- **操作类型**: {{ action.action_type }}
- **执行状态**: {{ action.status }}
- **开始时间**: {{ action.start_time }}
- **结束时间**: {{ action.end_time }}
- **执行耗时**: {{ action.duration }}秒

#### 执行参数
```json
{{ action.parameters | tojson(indent=2) }}
```

#### 执行结果
{% if action.status == "success" %}
✅ **执行成功**
- 响应状态: {{ action.response.status }}
- 响应数据: {{ action.response.data }}
{% elif action.status == "failed" %}
❌ **执行失败**
- 错误类型: {{ action.error.type }}
- 错误信息: {{ action.error.message }}
- 错误详情: {{ action.error.details }}
{% else %}
⏭️ **操作跳过**
- 跳过原因: {{ action.skip_reason }}
{% endif %}

{% if action.verification %}
#### 验证结果
- **验证状态**: {{ action.verification.status }}
- **验证详情**: {{ action.verification.details }}
{% endif %}

---
{% endfor %}

## 系统影响评估
{% for impact in system_impacts %}
- **{{ impact.component }}**: {{ impact.change_description }}
  - 影响程度: {{ impact.impact_level }}
  - 恢复时间: {{ impact.recovery_time }}
{% endfor %}

## 性能指标
- **平均操作耗时**: {{ avg_action_duration }}秒
- **接口调用次数**: {{ api_calls_count }}
- **数据传输量**: {{ data_transfer_size }}
- **网络延迟**: {{ network_latency }}ms

## 执行总结
{{ execution_summary }}

---
*本报告由智能运维系统自动生成*
        """
        
        return ReportTemplate(
            template_id="execution_default",
            template_name="默认执行报告模板",
            report_type=ReportType.EXECUTION,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF, ReportFormat.MARKDOWN],
            variables=["session_id", "generation_time", "start_time", "end_time",
                      "total_duration", "total_actions", "successful_actions",
                      "failed_actions", "skipped_actions", "success_rate",
                      "execution_actions", "system_impacts", "avg_action_duration",
                      "api_calls_count", "data_transfer_size", "network_latency",
                      "execution_summary"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_summary_template(self) -> ReportTemplate:
        """创建汇总报告模板"""
        template_content = """
# 智能运维汇总报告

## 报告概览
- **报告生成时间**: {{ generation_time }}
- **统计周期**: {{ start_time }} - {{ end_time }}
- **涵盖会话数**: {{ total_sessions }}

## 处理统计

### 问题类型分布
{% for category in problem_categories %}
- **{{ category.name }}**: {{ category.count }}次 ({{ category.percentage }}%)
{% endfor %}

### 解决情况统计
- **完全解决**: {{ fully_resolved }}次 ({{ fully_resolved_rate }}%)
- **部分解决**: {{ partially_resolved }}次 ({{ partially_resolved_rate }}%)
- **未解决**: {{ unresolved }}次 ({{ unresolved_rate }}%)

### 处理时效统计
- **平均处理时间**: {{ avg_processing_time }}
- **最快处理时间**: {{ min_processing_time }}
- **最慢处理时间**: {{ max_processing_time }}

## 智能体协作统计

### 各智能体使用情况
{% for agent in agent_usage %}
- **{{ agent.name }}**: 
  - 调用次数: {{ agent.calls }}
  - 成功率: {{ agent.success_rate }}%
  - 平均响应时间: {{ agent.avg_response_time }}秒
{% endfor %}

### 协作效率分析
- **平均协作轮次**: {{ avg_collaboration_rounds }}
- **协作成功率**: {{ collaboration_success_rate }}%

## 知识库使用统计

### 知识点命中情况
{% for knowledge in knowledge_hits %}
- **{{ knowledge.category }}**: {{ knowledge.hits }}次
  - 命中率: {{ knowledge.hit_rate }}%
  - 平均相关度: {{ knowledge.avg_relevance }}%
{% endfor %}

### 新增知识统计
- **新增诊断案例**: {{ new_diagnosis_cases }}个
- **新增解决方案**: {{ new_solutions }}个
- **知识库更新次数**: {{ knowledge_updates }}次

## 性能指标趋势

### 系统性能
- **平均响应时间**: {{ avg_system_response }}ms
- **系统可用性**: {{ system_availability }}%
- **并发处理能力**: {{ concurrent_capacity }}

### 用户满意度
- **平均满意度评分**: {{ avg_satisfaction_score }}/5
- **推荐指数**: {{ recommendation_score }}%

## 问题热点分析

### Top 5 常见问题
{% for issue in top_issues %}
{{ loop.index }}. **{{ issue.title }}**
   - 出现频次: {{ issue.frequency }}
   - 平均解决时间: {{ issue.avg_resolution_time }}
   - 解决成功率: {{ issue.success_rate }}%
{% endfor %}

### 建议改进点
{% for improvement in improvements %}
- **{{ improvement.area }}**: {{ improvement.suggestion }}
  - 优先级: {{ improvement.priority }}
  - 预估收益: {{ improvement.expected_benefit }}
{% endfor %}

## 总结
{{ summary }}

---
*本报告由智能运维系统自动生成*
        """
        
        return ReportTemplate(
            template_id="summary_default",
            template_name="默认汇总报告模板",
            report_type=ReportType.SUMMARY,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF, ReportFormat.MARKDOWN, ReportFormat.EXCEL],
            variables=["generation_time", "start_time", "end_time", "total_sessions",
                      "problem_categories", "fully_resolved", "partially_resolved",
                      "unresolved", "avg_processing_time", "agent_usage",
                      "knowledge_hits", "new_diagnosis_cases", "top_issues",
                      "improvements", "summary"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_incident_template(self) -> ReportTemplate:
        """创建事件报告模板"""
        # 简化版本，完整版本会更详细
        template_content = """
# 事件处理报告

## 事件概览
- **事件ID**: {{ incident_id }}
- **事件等级**: {{ incident_level }}
- **发生时间**: {{ incident_time }}
- **处理时间**: {{ resolution_time }}
- **影响范围**: {{ impact_scope }}

## 事件详情
{{ incident_details }}

## 处理过程
{% for step in resolution_steps %}
{{ loop.index }}. {{ step.description }} ({{ step.timestamp }})
{% endfor %}

## 根因分析
{{ root_cause_analysis }}

## 预防措施
{{ prevention_measures }}
        """
        
        return ReportTemplate(
            template_id="incident_default",
            template_name="默认事件报告模板",
            report_type=ReportType.INCIDENT,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF, ReportFormat.MARKDOWN],
            variables=["incident_id", "incident_level", "incident_time", 
                      "resolution_time", "impact_scope", "incident_details",
                      "resolution_steps", "root_cause_analysis", "prevention_measures"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_performance_template(self) -> ReportTemplate:
        """创建性能报告模板"""
        # 简化版本
        template_content = """
# 系统性能报告

## 性能概览
- **统计周期**: {{ start_time }} - {{ end_time }}
- **系统负载**: {{ system_load }}
- **处理请求数**: {{ total_requests }}

## 详细指标
{{ performance_details }}
        """
        
        return ReportTemplate(
            template_id="performance_default",
            template_name="默认性能报告模板", 
            report_type=ReportType.PERFORMANCE,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF],
            variables=["start_time", "end_time", "system_load", "total_requests", "performance_details"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_maintenance_template(self) -> ReportTemplate:
        """创建维护报告模板"""
        # 简化版本
        template_content = """
# 系统维护报告

## 维护概览
- **维护时间**: {{ maintenance_time }}
- **维护类型**: {{ maintenance_type }}
- **维护状态**: {{ maintenance_status }}

## 维护详情
{{ maintenance_details }}
        """
        
        return ReportTemplate(
            template_id="maintenance_default",
            template_name="默认维护报告模板",
            report_type=ReportType.MAINTENANCE,
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF],
            variables=["maintenance_time", "maintenance_type", "maintenance_status", "maintenance_details"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    async def _create_generic_template(self) -> ReportTemplate:
        """创建通用模板"""
        template_content = """
# 智能运维报告

## 基本信息
- **会话ID**: {{ session_id }}
- **报告时间**: {{ generation_time }}

## 报告内容
{{ report_content }}
        """
        
        return ReportTemplate(
            template_id="generic_default",
            template_name="通用报告模板",
            report_type=ReportType.SUMMARY,  # 默认为汇总类型
            template_content=template_content.strip(),
            css_styles=self._get_default_css(),
            javascript="",
            supported_formats=[ReportFormat.HTML, ReportFormat.PDF, ReportFormat.MARKDOWN],
            variables=["session_id", "generation_time", "report_content"],
            metadata={"version": "1.0", "author": "system"}
        )
    
    def _get_default_css(self) -> str:
        """获取默认CSS样式"""
        return """
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; line-height: 1.6; margin: 40px; }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
        h2 { color: #34495e; border-bottom: 1px solid #bdc3c7; padding-bottom: 5px; }
        h3 { color: #7f8c8d; }
        pre { background: #f8f9fa; padding: 15px; border-radius: 5px; overflow-x: auto; }
        code { background: #f1f2f6; padding: 2px 4px; border-radius: 3px; font-family: monospace; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #f2f2f2; font-weight: bold; }
        .success { color: #27ae60; }
        .error { color: #e74c3c; }
        .warning { color: #f39c12; }
        .info { color: #3498db; }
        """


# 导出主要类
__all__ = [
    'ReportTemplateManager',
    'ReportTemplate',
    'ReportData',
    'ReportRequest',
    'ReportSection',
    'ReportType',
    'ReportFormat',
    'ReportStatus'
]