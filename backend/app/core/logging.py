"""
日志配置模块
使用简单的控制台输出，不依赖 structlog
"""
import sys
import logging
from typing import Any, Dict, Optional
from app.core.config import settings


# 全局日志器字典
_loggers: Dict[str, "SimpleLogger"] = {}


def configure_logging() -> None:
    """配置应用日志 - 简单控制台输出"""
    
    # 设置日志级别
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # 强制设置为无缓冲模式
    import os
    os.environ['PYTHONUNBUFFERED'] = '1'
    
    # 重新配置 stdout 为无缓冲模式
    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__
    
    # 配置标准库logging - 简单格式
    logging.basicConfig(
        format="%(message)s",  # 只显示消息，不显示其他信息
        stream=sys.stdout,
        level=log_level,
        force=True
    )
    
    # 强制设置根日志器为实时输出
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # 清除所有现有的 handler
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 添加一个新的控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    root_logger.addHandler(console_handler)
    
    print("✅ 日志系统初始化完成 - 直接输出到控制台")
    print()


class SimpleLogger:
    """简单的日志器封装，直接使用 print"""
    
    def __init__(self, name: str):
        self.name = name
        self._logger = logging.getLogger(name)
    
    def _format_msg(self, msg: str, **kwargs) -> str:
        """格式化消息"""
        if kwargs:
            # 将关键字参数转换为字符串
            params = " ".join([f"{k}={v}" for k, v in kwargs.items()])
            return f"{msg} [{params}]"
        return msg
    
    def info(self, msg: str, **kwargs):
        """输出 INFO 级别日志"""
        formatted_msg = self._format_msg(msg, **kwargs)
        print(formatted_msg)
        sys.stdout.flush()
        self._logger.info(formatted_msg)
    
    def warning(self, msg: str, **kwargs):
        """输出 WARNING 级别日志"""
        formatted_msg = self._format_msg(msg, **kwargs)
        print(f"⚠️ {formatted_msg}")
        sys.stdout.flush()
        self._logger.warning(formatted_msg)
    
    def error(self, msg: str, **kwargs):
        """输出 ERROR 级别日志"""
        formatted_msg = self._format_msg(msg, **kwargs)
        print(f"❌ {formatted_msg}")
        sys.stdout.flush()
        self._logger.error(formatted_msg)
    
    def debug(self, msg: str, **kwargs):
        """输出 DEBUG 级别日志"""
        formatted_msg = self._format_msg(msg, **kwargs)
        if settings.debug:
            print(f"🐛 {formatted_msg}")
            sys.stdout.flush()
        self._logger.debug(formatted_msg)


def get_logger(name: Optional[str] = None) -> "SimpleLogger":
    """获取简单日志器"""
    if name is None:
        name = "app"
    
    if name not in _loggers:
        _loggers[name] = SimpleLogger(name)
    
    return _loggers[name]


def log_api_request(
    method: str,
    url: str,
    status_code: int,
    duration_ms: float,
    user_id: str = None,
    request_id: str = None,
    **kwargs: Any
) -> None:
    """记录API请求日志"""
    logger = get_logger("api")
    
    msg = f"API {method} {url} - {status_code} ({duration_ms:.2f}ms)"
    
    if status_code >= 500:
        logger.error(msg)
    elif status_code >= 400:
        logger.warning(msg)
    else:
        logger.info(msg)


def log_agent_activity(
    agent_name: str,
    activity: str,
    session_id: str = None,
    duration_ms: float = None,
    status: str = "success",
    **kwargs: Any
) -> None:
    """记录智能体活动日志"""
    logger = get_logger("agent")
    
    msg = f"Agent[{agent_name}] {activity} - {status}"
    if session_id:
        msg += f" (session: {session_id})"
    
    if status == "error":
        logger.error(msg)
    elif status == "warning":
        logger.warning(msg)
    else:
        logger.info(msg)


def log_execution_activity(
    command: str,
    status: str,
    session_id: str = None,
    execution_id: str = None,
    duration_ms: float = None,
    output: str = None,
    error: str = None,
    **kwargs: Any
) -> None:
    """记录执行活动日志"""
    logger = get_logger("execution")
    
    msg = f"Execute: {command} - {status}"
    
    if status == "failed":
        logger.error(msg)
    elif status == "timeout":
        logger.warning(msg)
    else:
        logger.info(msg)


def log_security_event(
    event_type: str,
    severity: str = "medium",
    user_id: str = None,
    ip_address: str = None,
    details: Dict[str, Any] = None,
    **kwargs: Any
) -> None:
    """记录安全事件日志"""
    logger = get_logger("security")
    
    msg = f"Security[{severity}]: {event_type}"
    if user_id:
        msg += f" (user: {user_id})"
    if ip_address:
        msg += f" (ip: {ip_address})"
    
    if severity in ["high", "critical"]:
        logger.error(msg)
    elif severity == "medium":
        logger.warning(msg)
    else:
        logger.info(msg)


# 初始化日志配置
configure_logging()