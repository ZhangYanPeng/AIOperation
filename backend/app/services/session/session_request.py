"""
会话上下文管理系统
设计标准化会话创建格式，包含问题描述、系统信息、组织信息等
"""
import time
import uuid
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
import json

from app.core.logging import get_logger

logger = get_logger(__name__)


class SessionStatus(str, Enum):
    """会话状态"""
    CREATED = "created"
    ACTIVE = "active"
    PROCESSING = "processing"
    WAITING_INPUT = "waiting_input"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class ProblemSeverity(str, Enum):
    """问题严重性"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class ProblemCategory(str, Enum):
    """问题分类"""
    NETWORK_CONNECTIVITY = "network_connectivity"
    DEVICE_HARDWARE = "device_hardware"
    SERVICE_UNAVAILABLE = "service_unavailable"
    PERFORMANCE_ISSUE = "performance_issue"
    SECURITY_INCIDENT = "security_incident"
    CONFIGURATION_ERROR = "configuration_error"
    CAPACITY_PLANNING = "capacity_planning"
    MAINTENANCE = "maintenance"
    OTHER = "other"


class ExecutionMode(str, Enum):
    """执行模式"""
    FULLY_AUTOMATIC = "fully_automatic"  # 全自动
    SEMI_AUTOMATIC = "semi_automatic"    # 半自动（需要确认）
    MANUAL_GUIDED = "manual_guided"      # 手动指导
    CONSULTATION_ONLY = "consultation_only"  # 仅咨询


@dataclass
class ContactInfo:
    """联系人信息"""
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None


@dataclass
class OrganizationInfo:
    """组织信息"""
    organization_id: str
    organization_name: str
    department: str
    location: str
    timezone: str = "UTC"
    business_hours: Optional[Dict[str, Any]] = None
    escalation_contacts: List[ContactInfo] = field(default_factory=list)
    sla_level: str = "standard"  # basic, standard, premium, enterprise
    
    def __post_init__(self):
        if self.business_hours is None:
            self.business_hours = {
                "weekdays": {"start": "09:00", "end": "17:00"},
                "weekends": {"start": "10:00", "end": "16:00"}
            }


@dataclass
class SystemInfo:
    """系统信息"""
    system_id: str
    system_name: str
    system_type: str  # network, server, application, database, etc.
    version: Optional[str] = None
    environment: str = "production"  # development, test, staging, production
    
    # 网络信息
    ip_addresses: List[str] = field(default_factory=list)
    hostnames: List[str] = field(default_factory=list)
    network_segments: List[str] = field(default_factory=list)
    
    # 硬件信息
    hardware_info: Optional[Dict[str, Any]] = None
    
    # 软件信息
    software_info: Optional[Dict[str, Any]] = None
    
    # 配置信息
    configuration: Optional[Dict[str, Any]] = None
    
    # 监控和状态
    monitoring_endpoints: List[str] = field(default_factory=list)
    last_known_status: Optional[str] = None
    
    def __post_init__(self):
        if self.hardware_info is None:
            self.hardware_info = {}
        if self.software_info is None:
            self.software_info = {}
        if self.configuration is None:
            self.configuration = {}


@dataclass
class ProblemDescription:
    """问题描述"""
    title: str
    description: str
    category: ProblemCategory
    severity: ProblemSeverity
    
    # 时间信息
    occurred_at: Optional[float] = None
    reported_at: float = field(default_factory=time.time)
    
    # 影响范围
    affected_systems: List[str] = field(default_factory=list)
    affected_users: Optional[int] = None
    business_impact: Optional[str] = None
    
    # 症状和表现
    symptoms: List[str] = field(default_factory=list)
    error_messages: List[str] = field(default_factory=list)
    reproduction_steps: List[str] = field(default_factory=list)
    
    # 环境和条件
    environmental_factors: Optional[Dict[str, Any]] = None
    recent_changes: List[str] = field(default_factory=list)
    
    # 已尝试的解决方案
    attempted_solutions: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.occurred_at is None:
            self.occurred_at = self.reported_at
        if self.environmental_factors is None:
            self.environmental_factors = {}


@dataclass
class SessionPreferences:
    """会话偏好设置"""
    execution_mode: ExecutionMode = ExecutionMode.SEMI_AUTOMATIC
    auto_execute_threshold: float = 0.9  # 自动执行的置信度阈值
    max_execution_time: int = 3600  # 最大执行时间（秒）
    require_approval: bool = True  # 是否需要审批
    notification_enabled: bool = True  # 是否启用通知
    language: str = "zh-CN"  # 界面语言
    
    # 高级设置
    enable_learning: bool = True  # 是否启用学习功能
    share_anonymous_data: bool = False  # 是否共享匿名数据
    custom_settings: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionContext:
    """会话上下文"""
    conversation_history: List[Dict[str, Any]] = field(default_factory=list)
    knowledge_references: List[str] = field(default_factory=list)
    executed_actions: List[Dict[str, Any]] = field(default_factory=list)
    collected_data: Dict[str, Any] = field(default_factory=dict)
    analysis_results: List[Dict[str, Any]] = field(default_factory=list)
    current_step: Optional[str] = None
    next_suggested_actions: List[str] = field(default_factory=list)


@dataclass
class SessionRequest:
    """标准化会话创建请求"""
    # 基本信息
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: float = field(default_factory=time.time)
    created_by: str = ""
    
    # 核心内容
    problem_description: ProblemDescription
    system_info: SystemInfo
    organization_info: OrganizationInfo
    
    # 联系人信息
    primary_contact: ContactInfo
    additional_contacts: List[ContactInfo] = field(default_factory=list)
    
    # 会话设置
    preferences: SessionPreferences = field(default_factory=SessionPreferences)
    
    # 初始上下文
    initial_context: SessionContext = field(default_factory=SessionContext)
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    def validate(self) -> List[str]:
        """验证会话请求的完整性"""
        errors = []
        
        # 验证必需字段
        if not self.problem_description.title.strip():
            errors.append("问题标题不能为空")
        
        if not self.problem_description.description.strip():
            errors.append("问题描述不能为空")
        
        if not self.system_info.system_id.strip():
            errors.append("系统ID不能为空")
        
        if not self.organization_info.organization_id.strip():
            errors.append("组织ID不能为空")
        
        if not self.primary_contact.name.strip():
            errors.append("主要联系人姓名不能为空")
        
        # 验证数据格式
        if self.problem_description.affected_users is not None:
            if self.problem_description.affected_users < 0:
                errors.append("受影响用户数不能为负数")
        
        if self.preferences.auto_execute_threshold < 0 or self.preferences.auto_execute_threshold > 1:
            errors.append("自动执行阈值必须在0-1之间")
        
        if self.preferences.max_execution_time < 60:
            errors.append("最大执行时间不能少于60秒")
        
        # 验证IP地址格式
        import ipaddress
        for ip in self.system_info.ip_addresses:
            try:
                ipaddress.ip_address(ip)
            except ValueError:
                errors.append(f"无效的IP地址格式: {ip}")
        
        return errors
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SessionRequest':
        """从字典创建实例"""
        # 处理嵌套对象
        if 'problem_description' in data:
            data['problem_description'] = ProblemDescription(**data['problem_description'])
        
        if 'system_info' in data:
            data['system_info'] = SystemInfo(**data['system_info'])
        
        if 'organization_info' in data:
            org_data = data['organization_info']
            if 'escalation_contacts' in org_data:
                org_data['escalation_contacts'] = [
                    ContactInfo(**contact) for contact in org_data['escalation_contacts']
                ]
            data['organization_info'] = OrganizationInfo(**org_data)
        
        if 'primary_contact' in data:
            data['primary_contact'] = ContactInfo(**data['primary_contact'])
        
        if 'additional_contacts' in data:
            data['additional_contacts'] = [
                ContactInfo(**contact) for contact in data['additional_contacts']
            ]
        
        if 'preferences' in data:
            data['preferences'] = SessionPreferences(**data['preferences'])
        
        if 'initial_context' in data:
            data['initial_context'] = SessionContext(**data['initial_context'])
        
        return cls(**data)


class SessionRequestBuilder:
    """会话请求构建器"""
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """重置构建器"""
        self._request = SessionRequest(
            problem_description=ProblemDescription(
                title="", 
                description="", 
                category=ProblemCategory.OTHER,
                severity=ProblemSeverity.MEDIUM
            ),
            system_info=SystemInfo(
                system_id="",
                system_name="",
                system_type=""
            ),
            organization_info=OrganizationInfo(
                organization_id="",
                organization_name="",
                department="",
                location=""
            ),
            primary_contact=ContactInfo(name="")
        )
        return self
    
    def with_problem(
        self,
        title: str,
        description: str,
        category: ProblemCategory = ProblemCategory.OTHER,
        severity: ProblemSeverity = ProblemSeverity.MEDIUM
    ):
        """设置问题信息"""
        self._request.problem_description.title = title
        self._request.problem_description.description = description
        self._request.problem_description.category = category
        self._request.problem_description.severity = severity
        return self
    
    def with_system(
        self,
        system_id: str,
        system_name: str,
        system_type: str,
        ip_addresses: List[str] = None,
        environment: str = "production"
    ):
        """设置系统信息"""
        self._request.system_info.system_id = system_id
        self._request.system_info.system_name = system_name
        self._request.system_info.system_type = system_type
        self._request.system_info.environment = environment
        if ip_addresses:
            self._request.system_info.ip_addresses = ip_addresses
        return self
    
    def with_organization(
        self,
        org_id: str,
        org_name: str,
        department: str,
        location: str,
        timezone: str = "UTC"
    ):
        """设置组织信息"""
        self._request.organization_info.organization_id = org_id
        self._request.organization_info.organization_name = org_name
        self._request.organization_info.department = department
        self._request.organization_info.location = location
        self._request.organization_info.timezone = timezone
        return self
    
    def with_contact(
        self,
        name: str,
        email: str = None,
        phone: str = None,
        role: str = None
    ):
        """设置主要联系人"""
        self._request.primary_contact = ContactInfo(
            name=name,
            email=email,
            phone=phone,
            role=role
        )
        return self
    
    def with_preferences(
        self,
        execution_mode: ExecutionMode = ExecutionMode.SEMI_AUTOMATIC,
        auto_execute_threshold: float = 0.9,
        require_approval: bool = True
    ):
        """设置会话偏好"""
        self._request.preferences.execution_mode = execution_mode
        self._request.preferences.auto_execute_threshold = auto_execute_threshold
        self._request.preferences.require_approval = require_approval
        return self
    
    def add_symptom(self, symptom: str):
        """添加症状"""
        self._request.problem_description.symptoms.append(symptom)
        return self
    
    def add_error_message(self, error_message: str):
        """添加错误信息"""
        self._request.problem_description.error_messages.append(error_message)
        return self
    
    def add_affected_system(self, system_id: str):
        """添加受影响系统"""
        self._request.problem_description.affected_systems.append(system_id)
        return self
    
    def add_tag(self, tag: str):
        """添加标签"""
        self._request.tags.append(tag)
        return self
    
    def build(self) -> SessionRequest:
        """构建会话请求"""
        return self._request


class SessionRequestTemplate:
    """会话请求模板"""
    
    @staticmethod
    def network_connectivity_issue() -> SessionRequest:
        """网络连通性问题模板"""
        builder = SessionRequestBuilder()
        return builder.with_problem(
            title="网络连通性问题",
            description="无法访问目标服务器或网络设备",
            category=ProblemCategory.NETWORK_CONNECTIVITY,
            severity=ProblemSeverity.HIGH
        ).with_preferences(
            execution_mode=ExecutionMode.SEMI_AUTOMATIC,
            auto_execute_threshold=0.8
        ).build()
    
    @staticmethod
    def device_hardware_failure() -> SessionRequest:
        """设备硬件故障模板"""
        builder = SessionRequestBuilder()
        return builder.with_problem(
            title="设备硬件故障",
            description="设备出现硬件相关故障或异常",
            category=ProblemCategory.DEVICE_HARDWARE,
            severity=ProblemSeverity.CRITICAL
        ).with_preferences(
            execution_mode=ExecutionMode.MANUAL_GUIDED,
            require_approval=True
        ).build()
    
    @staticmethod
    def performance_issue() -> SessionRequest:
        """性能问题模板"""
        builder = SessionRequestBuilder()
        return builder.with_problem(
            title="系统性能问题",
            description="系统响应缓慢或性能下降",
            category=ProblemCategory.PERFORMANCE_ISSUE,
            severity=ProblemSeverity.MEDIUM
        ).with_preferences(
            execution_mode=ExecutionMode.FULLY_AUTOMATIC,
            auto_execute_threshold=0.9
        ).build()
    
    @staticmethod
    def security_incident() -> SessionRequest:
        """安全事件模板"""
        builder = SessionRequestBuilder()
        return builder.with_problem(
            title="安全事件",
            description="检测到可能的安全威胁或异常活动",
            category=ProblemCategory.SECURITY_INCIDENT,
            severity=ProblemSeverity.EMERGENCY
        ).with_preferences(
            execution_mode=ExecutionMode.MANUAL_GUIDED,
            require_approval=True,
            notification_enabled=True
        ).build()


class SessionRequestValidator:
    """会话请求验证器"""
    
    @staticmethod
    def validate_comprehensive(request: SessionRequest) -> Dict[str, Any]:
        """全面验证会话请求"""
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        # 基础验证
        basic_errors = request.validate()
        validation_result['errors'].extend(basic_errors)
        
        # 业务逻辑验证
        business_warnings = SessionRequestValidator._validate_business_logic(request)
        validation_result['warnings'].extend(business_warnings)
        
        # 安全性检查
        security_warnings = SessionRequestValidator._validate_security(request)
        validation_result['warnings'].extend(security_warnings)
        
        # 建议生成
        suggestions = SessionRequestValidator._generate_suggestions(request)
        validation_result['suggestions'].extend(suggestions)
        
        # 更新验证状态
        validation_result['valid'] = len(validation_result['errors']) == 0
        
        return validation_result
    
    @staticmethod
    def _validate_business_logic(request: SessionRequest) -> List[str]:
        """业务逻辑验证"""
        warnings = []
        
        # 检查严重性和执行模式的匹配
        if (request.problem_description.severity in [ProblemSeverity.CRITICAL, ProblemSeverity.EMERGENCY] and
            request.preferences.execution_mode == ExecutionMode.FULLY_AUTOMATIC):
            warnings.append("严重或紧急问题建议使用手动或半自动模式")
        
        # 检查业务时间
        current_hour = datetime.now().hour
        if (request.organization_info.business_hours and
            not (9 <= current_hour <= 17) and
            request.problem_description.severity == ProblemSeverity.LOW):
            warnings.append("非工作时间的低优先级问题可能处理延迟")
        
        # 检查受影响用户数与严重性的匹配
        if (request.problem_description.affected_users and
            request.problem_description.affected_users > 100 and
            request.problem_description.severity == ProblemSeverity.LOW):
            warnings.append("影响大量用户的问题严重性可能被低估")
        
        return warnings
    
    @staticmethod
    def _validate_security(request: SessionRequest) -> List[str]:
        """安全性验证"""
        warnings = []
        
        # 检查敏感操作
        if request.problem_description.category == ProblemCategory.SECURITY_INCIDENT:
            if not request.preferences.require_approval:
                warnings.append("安全事件建议启用审批流程")
        
        # 检查生产环境操作
        if (request.system_info.environment == "production" and
            request.preferences.execution_mode == ExecutionMode.FULLY_AUTOMATIC):
            warnings.append("生产环境建议使用半自动或手动模式")
        
        return warnings
    
    @staticmethod
    def _generate_suggestions(request: SessionRequest) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        # 完善信息建议
        if not request.problem_description.symptoms:
            suggestions.append("建议添加具体症状描述")
        
        if not request.problem_description.error_messages:
            suggestions.append("建议提供相关错误信息")
        
        if not request.system_info.monitoring_endpoints:
            suggestions.append("建议提供监控端点以便自动数据收集")
        
        if not request.additional_contacts:
            suggestions.append("建议添加备用联系人")
        
        # 优化建议
        if request.preferences.auto_execute_threshold < 0.7:
            suggestions.append("较低的自动执行阈值可能导致误操作")
        
        return suggestions


# 使用示例
def create_sample_session_request() -> SessionRequest:
    """创建示例会话请求"""
    builder = SessionRequestBuilder()
    
    return builder.with_problem(
        title="交换机端口故障",
        description="办公区域网络断开，无法访问服务器",
        category=ProblemCategory.NETWORK_CONNECTIVITY,
        severity=ProblemSeverity.HIGH
    ).with_system(
        system_id="SW-001",
        system_name="核心交换机01",
        system_type="network_switch",
        ip_addresses=["192.168.1.10"],
        environment="production"
    ).with_organization(
        org_id="ORG-001",
        org_name="示例公司",
        department="IT部门",
        location="北京总部",
        timezone="Asia/Shanghai"
    ).with_contact(
        name="张三",
        email="zhangsan@example.com",
        phone="13800138000",
        role="网络管理员"
    ).with_preferences(
        execution_mode=ExecutionMode.SEMI_AUTOMATIC,
        auto_execute_threshold=0.8,
        require_approval=True
    ).add_symptom("办公区域所有设备断网").add_symptom("交换机状态指示灯异常").add_error_message("ping: connect: Network is unreachable").add_affected_system("SW-001").add_tag("urgent").add_tag("network").build()


if __name__ == "__main__":
    # 测试示例
    request = create_sample_session_request()
    
    # 验证请求
    validation = SessionRequestValidator.validate_comprehensive(request)
    print("验证结果:", validation)
    
    # 转换为JSON
    request_json = json.dumps(request.to_dict(), indent=2, ensure_ascii=False)
    print("JSON格式:", request_json)