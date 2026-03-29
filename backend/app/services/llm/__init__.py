"""
LLM服务模块
提供统一的大语言模型服务接口
"""
from app.services.llm.ollama_client import get_ollama_client
from app.services.llm.llm_service import get_llm_service

__all__ = [
    "get_ollama_client",
    "get_llm_service"
]