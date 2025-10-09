"""
核心配置模块
使用 Pydantic Settings 管理应用配置
"""
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """数据库配置"""
    model_config = SettingsConfigDict(env_prefix="DATABASE_")
    
    url: str = Field(default="postgresql+asyncpg://user:pass@localhost:5432/diagnosis")
    pool_size: int = Field(default=20)
    max_overflow: int = Field(default=10)
    echo: bool = Field(default=False)


class RedisSettings(BaseSettings):
    """Redis配置"""
    model_config = SettingsConfigDict(env_prefix="REDIS_")
    
    url: str = Field(default="redis://localhost:6379/0")
    password: Optional[str] = Field(default=None)
    max_connections: int = Field(default=20)
    decode_responses: bool = Field(default=True)


class KafkaSettings(BaseSettings):
    """Kafka配置"""
    model_config = SettingsConfigDict(env_prefix="KAFKA_")
    
    bootstrap_servers: str = Field(default="localhost:9092")
    consumer_group: str = Field(default="ai_operation_group")
    auto_offset_reset: str = Field(default="latest")
    enable_auto_commit: bool = Field(default=False)


class ChromaSettings(BaseSettings):
    """Chroma向量数据库配置"""
    model_config = SettingsConfigDict(env_prefix="CHROMA_")
    
    host: str = Field(default="localhost")
    port: int = Field(default=8000)
    collection_name: str = Field(default="knowledge_base")


class ElasticsearchSettings(BaseSettings):
    """Elasticsearch配置"""
    model_config = SettingsConfigDict(env_prefix="ELASTICSEARCH_")
    
    url: str = Field(default="http://localhost:9200")
    username: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)
    verify_certs: bool = Field(default=False)


class OllamaSettings(BaseSettings):
    """Ollama大模型配置"""
    model_config = SettingsConfigDict(env_prefix="OLLAMA_")
    
    base_url: str = Field(default="http://localhost:11434")
    default_model: str = Field(default="qwen2:7b")
    timeout: int = Field(default=300)  # 总超时5分钟
    read_timeout: int = Field(default=300)  # 读取超时优化为5分钟，平衡响应性能
    connect_timeout: int = Field(default=10)  # 连接超时优化为10秒，快速失败检测
    max_retries: int = Field(default=2)  # 减少重试次数，快速失败
    max_connections: int = Field(default=20)  # 支持更高并发
    max_keepalive_connections: int = Field(default=10)  # 减少连接建立开销


class JWTSettings(BaseSettings):
    """JWT认证配置"""
    model_config = SettingsConfigDict(env_prefix="JWT_")
    
    secret_key: str = Field(default="your-super-secret-jwt-key-change-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=60)
    refresh_token_expire_days: int = Field(default=7)


class APISettings(BaseSettings):
    """API配置"""
    model_config = SettingsConfigDict(env_prefix="API_")
    
    v1_prefix: str = Field(default="/api/v1")
    max_requests_per_minute: int = Field(default=100)


class SecuritySettings(BaseSettings):
    """安全配置"""
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_requests: int = Field(default=100)
    rate_limit_window: int = Field(default=60)
    cors_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:3001", "http://localhost:8080", "http://localhost:8000"])


class ExecutionSettings(BaseSettings):
    """执行引擎配置"""
    model_config = SettingsConfigDict(env_prefix="EXECUTION_")
    
    timeout: int = Field(default=300)
    max_concurrent_executions: int = Field(default=10)
    allowed_commands: List[str] = Field(
        default=["ls", "ps", "top", "netstat", "systemctl status", "df", "free"]
    )


class FileSettings(BaseSettings):
    """文件配置"""
    max_upload_size: int = Field(default=10485760)  # 10MB
    allowed_file_types: List[str] = Field(default=["txt", "pdf", "doc", "docx", "md"])
    upload_dir: str = Field(default="./uploads")


class Settings(BaseSettings):
    """主配置类"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # 应用基础配置
    app_name: str = Field(default="AI Operation System")
    app_version: str = Field(default="1.0.0")
    app_description: str = Field(default="运维智能诊断系统")
    debug: bool = Field(default=True)
    log_level: str = Field(default="INFO")
    
    # 服务器配置
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    reload: bool = Field(default=True)
    
    # 监控配置
    prometheus_enabled: bool = Field(default=True)
    prometheus_port: int = Field(default=9090)
    
    # 组合配置
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    kafka: KafkaSettings = Field(default_factory=KafkaSettings)
    chroma: ChromaSettings = Field(default_factory=ChromaSettings)
    elasticsearch: ElasticsearchSettings = Field(default_factory=ElasticsearchSettings)
    ollama: OllamaSettings = Field(default_factory=OllamaSettings)
    jwt: JWTSettings = Field(default_factory=JWTSettings)
    api: APISettings = Field(default_factory=APISettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    execution: ExecutionSettings = Field(default_factory=ExecutionSettings)
    files: FileSettings = Field(default_factory=FileSettings)
    
    @property
    def database_url(self) -> str:
        """获取数据库URL"""
        return self.database.url
    
    @property
    def redis_url(self) -> str:
        """获取Redis URL"""
        return self.redis.url
    
    def get_cors_origins(self) -> List[str]:
        """获取CORS配置"""
        return self.security.cors_origins


# 全局配置实例
settings = Settings()