"""
安全工具模块
包含密码哈希、JWT token生成和验证等安全功能
"""
from datetime import datetime, timedelta
from typing import Any, Union, Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import settings

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(
    subject: Union[str, Any], 
    expires_delta: Optional[timedelta] = None
) -> str:
    """创建访问令牌"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.jwt.access_token_expire_minutes
        )
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.jwt.secret_key, 
        algorithm=settings.jwt.algorithm
    )
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any]) -> str:
    """创建刷新令牌"""
    expire = datetime.utcnow() + timedelta(
        days=settings.jwt.refresh_token_expire_days
    )
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(
        to_encode,
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm
    )
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """验证令牌并返回用户ID"""
    try:
        payload = jwt.decode(
            token,
            settings.jwt.secret_key,
            algorithms=[settings.jwt.algorithm]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        return user_id
    except JWTError:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    try:
        # 限制密码长度以防止bcrypt错误
        if len(plain_password.encode('utf-8')) > 72:
            return False
        
        return pwd_context.verify(plain_password, hashed_password)
    except ValueError as e:
        # 处理bcrypt的长度限制错误
        if "password cannot be longer than 72 bytes" in str(e):
            return False
        raise
    except Exception as e:
        # 记录其他错误
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Password verification error: {e}")
        return False


def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)


def generate_api_key() -> str:
    """生成API密钥"""
    import secrets
    return secrets.token_urlsafe(32)


def is_safe_command(command: str) -> bool:
    """检查命令是否安全"""
    # 提取命令的第一个词（命令名）
    cmd_name = command.strip().split()[0] if command.strip() else ""
    
    # 检查是否在允许的命令列表中
    return cmd_name in settings.execution.allowed_commands


def sanitize_input(text: str) -> str:
    """清理用户输入，防止注入攻击"""
    import html
    import re
    
    # HTML转义
    text = html.escape(text)
    
    # 移除潜在的危险字符
    dangerous_chars = [";", "&", "|", "`", "$", "(", ")", "<", ">"]
    for char in dangerous_chars:
        text = text.replace(char, "")
    
    # 限制长度
    max_length = 1000
    if len(text) > max_length:
        text = text[:max_length]
    
    return text.strip()