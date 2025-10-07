from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # 基础配置
    APP_NAME: str = "运维智能诊断系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # 数据库配置
    DATABASE_URL: str = "postgresql://user:pass@localhost:5432/diagnosis"
    
    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379"
    
    # Kafka 配置
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9093"
    
    # Elasticsearch 配置
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    
    # Ollama 大模型配置
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_MODEL: str = "qwen2:7b"
    MODEL_TEMPERATURE: float = 0.7
    MODEL_MAX_TOKENS: int = 2000
    ENABLE_STREAMING: bool = True
    
    # 超时配置 - 增加超时时间以解决ReadTimeout问题
    OLLAMA_TIMEOUT: int = 300  # 总超时时间5分钟
    OLLAMA_READ_TIMEOUT: int = 600  # 读取超时10分钟
    OLLAMA_CONNECT_TIMEOUT: int = 30  # 连接超时30秒
    
    # Chroma 向量数据库配置
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALGORITHM: str = "HS256"
    
    # AgentScope 配置
    AGENTSCOPE_LOGGING_LEVEL: str = "INFO"
    AGENTSCOPE_SAVE_LOG: bool = True
    AGENTSCOPE_SAVE_API_INVOKE: bool = True
    
    # 知识库配置
    KNOWLEDGE_CHUNK_SIZE: int = 1000
    KNOWLEDGE_OVERLAP: int = 200
    MAX_SEARCH_RESULTS: int = 10
    
    # 文件上传配置
    MAX_FILE_SIZE: str = "50MB"
    ALLOWED_FILE_TYPES: List[str] = [".md", ".txt", ".docx", ".pdf", ".xlsx"]
    
    # 会话配置
    SESSION_TIMEOUT: int = 1800
    MAX_SESSION_TURNS: int = 20
    
    # 性能配置
    WORKER_PROCESSES: int = 1
    MAX_CONNECTIONS: int = 1000
    KEEPALIVE_TIMEOUT: int = 5
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @property
    def CHROMA_URL(self) -> str:
        """Chroma 完整 URL"""
        return f"http://{self.CHROMA_HOST}:{self.CHROMA_PORT}"
    
    @property
    def max_file_size_bytes(self) -> int:
        """最大文件大小（字节）"""
        size_str = self.MAX_FILE_SIZE.upper()
        if size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)


# 创建全局配置实例
settings = Settings()