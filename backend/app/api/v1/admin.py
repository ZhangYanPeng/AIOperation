"""
管理员API路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import get_session, User
from app.api.v1.auth import get_current_user
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """要求管理员权限"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    return current_user


@router.get("/users")
async def get_all_users(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session)
):
    """获取所有用户列表"""
    # TODO: 实现获取所有用户
    return {"message": "获取所有用户列表", "admin_id": str(admin_user.id)}


@router.get("/system/status")
async def get_system_status(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session)
):
    """获取系统状态"""
    # TODO: 实现系统状态检查
    return {"message": "系统状态", "admin_id": str(admin_user.id)}