"""
统一配置管理系统
基于Pydantic Settings实现多层次配置管理
支持配置优先级：命令行参数 > 环境变量 > 配置文件 > 默认值
"""

from typing import List, Optional, Dict, Any
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import os
import yaml


class ApplicationConfig(BaseSettings):
    """应用基础配置"""
    model_config = SettingsConfigDict(env_prefix="APP_")
    
    name: str = Field(default="运维智能诊断系统", description="应用名称")
    version: str = Field(default="1.0.0", description="应用版本")
    debug_mode: bool = Field(default=False, description="调试模式")
    log_level: str = Field(default="INFO", description="日志级别")
    host: str = Field(default="0.0.0.0", description="服务主机")
    port: int = Field(default=8000, description="服务端口")
    worker_count: int = Field(default=1, description="工作进程数")
    

class ElasticsearchConfig(BaseSettings):
    """Elasticsearch配置"""
    model_config = SettingsConfigDict(env_prefix="ELASTICSEARCH_")
    
    url: str = Field(default="http://localhost:9200", description="Elasticsearch地址")
    username: Optional[str] = Field(default=None, description="用户名")
    password: Optional[str] = Field(default=None, description="密码")
    index_prefix: str = Field(default="ai_operation", description="索引前缀")
    connection_timeout: int = Field(default=30, description="连接超时(秒)")
    request_timeout: int = Field(default=60, description="请求超时(秒)")
    ssl_verify: bool = Field(default=False, description="SSL验证")
    max_retries: int = Field(default=3, description="最大重试次数")
    
    @validator("url")
    def validate_url(cls, v):
        if not v.startswith(("http://", "https://")):
            raise ValueError("Elasticsearch URL必须以http://或https://开头")
        return v.rstrip("/")


class CacheConfig(BaseSettings):
    """缓存配置(Redis)"""
    model_config = SettingsConfigDict(env_prefix="REDIS_")
    
    url: str = Field(default="redis://localhost:6379/0", description="Redis地址")
    password: Optional[str] = Field(default=None, description="Redis密码")
    max_connections: int = Field(default=20, description="最大连接数")
    decode_responses: bool = Field(default=True, description="解码响应")
    connection_timeout: int = Field(default=5, description="连接超时(秒)")
    socket_timeout: int = Field(default=5, description="Socket超时(秒)")


class AIServicesConfig(BaseSettings):
    """AI服务配置"""
    model_config = SettingsConfigDict(env_prefix="OLLAMA_")
    
    base_url: str = Field(default="http://localhost:11434", description="Ollama基础URL")
    default_model: str = Field(default="qwen2:7b", description="默认模型")
    request_timeout: int = Field(default=120, description="请求超时(秒)")
    max_retries: int = Field(default=3, description="最大重试次数")
    temperature: float = Field(default=0.7, description="温度参数")
    max_tokens: int = Field(default=2000, description="最大Token数")
    stream: bool = Field(default=True, description="启用流式输出")
    
    @validator("temperature")
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError("温度参数必须在0-2之间")
        return v


class SecurityConfig(BaseSettings):
    """安全配置"""
    model_config = SettingsConfigDict(env_prefix="SECURITY_")
    
    jwt_secret_key: str = Field(
        default="change-this-secret-key-in-production",
        description="JWT密钥",
        min_length=32
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT算法")
    token_expire_minutes: int = Field(default=60, description="Token过期时间(分钟)")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="CORS允许的源"
    )
    rate_limit_per_minute: int = Field(default=60, description="每分钟请求限制")
    
    @validator("jwt_secret_key")
    def validate_secret_key(cls, v):
        if len(v) < 32:
            raise ValueError("JWT密钥长度必须至少32字符")
        if v == "change-this-secret-key-in-production":
            import warnings
            warnings.warn("使用默认JWT密钥，生产环境请修改！")
        return v


class MonitoringConfig(BaseSettings):
    """监控配置"""
    model_config = SettingsConfigDict(env_prefix="MONITORING_")
    
    enable_metrics: bool = Field(default=True, description="启用指标收集")
    metrics_port: int = Field(default=9090, description="指标端口")
    health_check_interval: int = Field(default=30, description="健康检查间隔(秒)")
    log_requests: bool = Field(default=True, description="记录请求日志")


class FileStorageConfig(BaseSettings):
    """文件存储配置"""
    model_config = SettingsConfigDict(env_prefix="STORAGE_")
    
    upload_dir: str = Field(default="./uploads", description="上传目录")
    knowledge_base_dir: str = Field(default="./knowledge_base", description="知识库目录")
    max_file_size_mb: int = Field(default=50, description="最大文件大小(MB)")
    allowed_extensions: List[str] = Field(
        default=[".md", ".txt", ".docx", ".pdf", ".xlsx"],
        description="允许的文件扩展名"
    )
    
    @property
    def max_file_size_bytes(self) -> int:
        """最大文件大小(字节)"""
        return self.max_file_size_mb * 1024 * 1024


class KnowledgeConfig(BaseSettings):
    """知识库配置"""
    model_config = SettingsConfigDict(env_prefix="KNOWLEDGE_")
    
    chunk_size: int = Field(default=1000, description="分块大小")
    overlap: int = Field(default=200, description="重叠大小")
    max_search_results: int = Field(default=10, description="最大搜索结果数")
    similarity_threshold: float = Field(default=0.7, description="相似度阈值")


class SessionConfig(BaseSettings):
    """会话配置"""
    model_config = SettingsConfigDict(env_prefix="SESSION_")
    
    timeout: int = Field(default=1800, description="会话超时(秒)")
    max_turns: int = Field(default=20, description="最大对话轮次")
    max_concurrent: int = Field(default=100, description="最大并发会话数")


class UnifiedConfig(BaseSettings):
    """统一配置中心"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False
    )
    
    # 各配置模块
    application: ApplicationConfig = Field(default_factory=ApplicationConfig)
    elasticsearch: ElasticsearchConfig = Field(default_factory=ElasticsearchConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    ai_services: AIServicesConfig = Field(default_factory=AIServicesConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    file_storage: FileStorageConfig = Field(default_factory=FileStorageConfig)
    knowledge: KnowledgeConfig = Field(default_factory=KnowledgeConfig)
    session: SessionConfig = Field(default_factory=SessionConfig)
    
    @classmethod
    def load_from_yaml(cls, config_file: str = "config.yaml") -> "UnifiedConfig":
        """从YAML配置文件加载配置"""
        config_path = Path(config_file)
        
        if not config_path.exists():
            return cls()
        
        with open(config_path, 'r', encoding='utf-8') as f:
            yaml_config = yaml.safe_load(f) or {}
        
        return cls(**yaml_config)
    
    @classmethod
    def load_from_env(cls, env: str = "production") -> "UnifiedConfig":
        """从环境特定配置加载"""
        # 首先加载基础配置
        config = cls.load_from_yaml()
        
        # 然后加载环境特定的.env文件
        env_file = f".env.{env}"
        if Path(env_file).exists():
            config_dict = {}
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        config_dict[key] = value
            
            # 更新环境变量
            os.environ.update(config_dict)
        
        # 重新创建配置实例以应用环境变量
        return cls()
    
    def validate_config(self) -> Dict[str, Any]:
        """验证配置完整性"""
        validation_results = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # 检查Elasticsearch连接
        if not self.elasticsearch.url:
            validation_results["errors"].append("Elasticsearch URL未配置")
            validation_results["valid"] = False
        
        # 检查安全配置
        if self.security.jwt_secret_key == "change-this-secret-key-in-production":
            validation_results["warnings"].append("JWT密钥使用默认值，生产环境请修改")
        
        # 检查文件存储目录
        for dir_path in [self.file_storage.upload_dir, self.file_storage.knowledge_base_dir]:
            path = Path(dir_path)
            if not path.exists():
                try:
                    path.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    validation_results["errors"].append(f"无法创建目录 {dir_path}: {e}")
                    validation_results["valid"] = False
        
        return validation_results
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "application": self.application.model_dump(),
            "elasticsearch": self.elasticsearch.model_dump(),
            "cache": self.cache.model_dump(),
            "ai_services": self.ai_services.model_dump(),
            "security": {
                **self.security.model_dump(),
                "jwt_secret_key": "***HIDDEN***"  # 隐藏敏感信息
            },
            "monitoring": self.monitoring.model_dump(),
            "file_storage": self.file_storage.model_dump(),
            "knowledge": self.knowledge.model_dump(),
            "session": self.session.model_dump(),
        }


# 创建全局配置实例
def get_config(env: Optional[str] = None) -> UnifiedConfig:
    """获取配置实例"""
    if env:
        return UnifiedConfig.load_from_env(env)
    
    # 优先从环境变量获取环境类型
    env_type = os.getenv("ENVIRONMENT", "production")
    
    # 尝试加载YAML配置
    try:
        config = UnifiedConfig.load_from_yaml()
    except Exception:
        config = UnifiedConfig()
    
    return config


# 默认配置实例
config = get_config()
