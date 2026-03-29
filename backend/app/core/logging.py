"""
日志配置模块
使用 structlog 提供结构化日志
"""
import sys
import logging
from typing import Any, Dict, Optional
import structlog
from structlog import contextvars
from app.core.config import settings


def configure_logging() -> None:
    """配置应用日志"""
    
    # 设置日志级别
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # 强制设置为无缓冲模式
    import os
    os.environ['PYTHONUNBUFFERED'] = '1'
    
    # 重新配置 stdout 为无缓冲模式
    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__
    
    # 配置标准库logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
        force=True  # 强制重新配置
    )
    
    # 强制设置根日志器为实时输出
    root_logger = logging.getLogger()
    for handler in root_logger.handlers:
        if hasattr(handler, 'stream') and hasattr(handler.stream, 'flush'):
            handler.stream.flush()
        if hasattr(handler, 'setLevel'):
            handler.setLevel(log_level)
    
    # 配置structlog
    structlog.configure(
        processors=[
            # 清理栈信息
            structlog.stdlib.filter_by_level,
            # 添加调用者信息
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            # 添加时间戳
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="ISO"),
            # 添加调用位置
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # 添加上下文变量
            contextvars.merge_contextvars,
            # JSON格式化器（生产环境）或开发格式化器
            _get_log_renderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def _get_log_renderer():
    """根据环境选择日志渲染器"""
    if settings.debug:
        # 开发环境：彩色控制台输出
        return structlog.dev.ConsoleRenderer(colors=True)
    else:
        # 生产环境：JSON格式
        return structlog.processors.JSONRenderer()


def get_logger(name: str = None) -> structlog.BoundLogger:
    """获取结构化日志器"""
    return structlog.get_logger(name)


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
    
    log_data = {
        "event": "api_request",
        "method": method,
        "url": url,
        "status_code": status_code,
        "duration_ms": duration_ms,
        **kwargs
    }
    
    if user_id:
        log_data["user_id"] = user_id
    if request_id:
        log_data["request_id"] = request_id
    
    if status_code >= 500:
        logger.error(**log_data)
    elif status_code >= 400:
        logger.warning(**log_data)
    else:
        logger.info(**log_data)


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
    
    log_data = {
        "event": "agent_activity",
        "agent_name": agent_name,
        "activity": activity,
        "status": status,
        **kwargs
    }
    
    if session_id:
        log_data["session_id"] = session_id
    if duration_ms:
        log_data["duration_ms"] = duration_ms
    
    if status == "error":
        logger.error("Agent activity failed", **log_data)
    elif status == "warning":
        logger.warning("Agent activity warning", **log_data)
    else:
        logger.info("Agent activity completed", **log_data)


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
    
    log_data = {
        "event": "command_execution",
        "command": command,
        "status": status,
        **kwargs
    }
    
    if session_id:
        log_data["session_id"] = session_id
    if execution_id:
        log_data["execution_id"] = execution_id
    if duration_ms:
        log_data["duration_ms"] = duration_ms
    if output:
        log_data["output"] = output[:500]  # 限制输出长度
    if error:
        log_data["error"] = error
    
    if status == "failed":
        logger.error("Command execution failed", **log_data)
    elif status == "timeout":
        logger.warning("Command execution timeout", **log_data)
    else:
        logger.info("Command execution completed", **log_data)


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
    
    log_data = {
        "event": "security_event",
        "event_type": event_type,
        "severity": severity,
        **kwargs
    }
    
    if user_id:
        log_data["user_id"] = user_id
    if ip_address:
        log_data["ip_address"] = ip_address
    if details:
        log_data.update(details)
    
    if severity in ["high", "critical"]:
        logger.error("Security event detected", **log_data)
    elif severity == "medium":
        logger.warning("Security event detected", **log_data)
    else:
        logger.info("Security event detected", **log_data)


# 初始化日志配置
configure_logging()