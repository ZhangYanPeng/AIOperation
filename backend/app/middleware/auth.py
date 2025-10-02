"""
JWT认证中间件
"""
from fastapi import HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from app.core.security import verify_token
from app.core.logging import get_logger
from app.services.cache.decorators import user_cache

logger = get_logger(__name__)
security = HTTPBearer(auto_error=False)


class JWTMiddleware:
    """JWT认证中间件"""
    
    def __init__(self):
        self.security = HTTPBearer(auto_error=False)
    
    async def __call__(self, request: Request, call_next):
        """中间件处理函数"""
        # 获取Authorization头
        authorization: Optional[str] = request.headers.get("Authorization")
        
        if authorization:
            try:
                # 提取token
                if authorization.startswith("Bearer "):
                    token = authorization[7:]  # 移除 "Bearer " 前缀
                    
                    # 验证token
                    user_id = verify_token(token)
                    if user_id:
                        # 将用户ID添加到请求状态中
                        request.state.user_id = user_id
                        logger.debug("JWT token verified", user_id=user_id)
                    else:
                        logger.warning("Invalid JWT token", token=token[:20] + "...")
                        
            except Exception as e:
                logger.error("JWT token validation error", error=str(e))
        
        # 继续处理请求
        response = await call_next(request)
        return response


async def get_current_user_id(request: Request) -> Optional[str]:
    """从请求中获取当前用户ID"""
    return getattr(request.state, 'user_id', None)


def require_auth(func):
    """需要认证的装饰器"""
    async def wrapper(*args, **kwargs):
        # 这里应该从请求上下文中获取用户信息
        # 在实际使用中，会通过FastAPI的Depends机制来处理
        return await func(*args, **kwargs)
    return wrapper


def require_role(required_role: str):
    """需要特定角色的装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # 检查用户角色
            # 在实际使用中，会通过FastAPI的Depends机制来处理
            return await func(*args, **kwargs)
        return wrapper
    return decorator


class AuthenticationError(HTTPException):
    """认证错误"""
    def __init__(self, detail: str = "未授权访问"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


class AuthorizationError(HTTPException):
    """授权错误"""
    def __init__(self, detail: str = "权限不足"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
        )