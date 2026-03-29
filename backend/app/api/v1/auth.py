"""
认证相关API路由
"""
from datetime import timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from pydantic import BaseModel

from app.core.config import settings
from app.core.security import (
    verify_password, 
    get_password_hash,
    create_access_token,
    create_refresh_token,
    verify_token
)
from app.core.logging import get_logger
from app.models.database import get_session, User
from app.models.schemas.auth import (
    LoginRequest,
    LoginResponse, 
    RefreshTokenRequest,
    RegisterRequest,
    UserResponse
)
from app.services.auth import AuthService
from app.middleware.auth import require_auth

router = APIRouter()
security = HTTPBearer()
logger = get_logger(__name__)


@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_session)
):
    """用户登录"""
    
    # 添加调试日志
    logger.info(f"Login attempt for username: {login_data.username}")
    
    # 查找用户
    stmt = select(User).where(User.username == login_data.username)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        logger.warning(f"User not found: {login_data.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 验证密码
    password_valid = verify_password(login_data.password, user.password_hash)
    logger.info(f"Password verification for {login_data.username}: {password_valid}")
    
    if not password_valid:
        logger.warning(f"Invalid password for user: {login_data.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户账户已被禁用"
        )
    
    # 生成令牌
    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))
    
    logger.info("User logged in", user_id=str(user.id), username=user.username)
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.jwt.access_token_expire_minutes * 60,
        user=UserResponse(
            id=str(user.id),
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active
        )
    )


@router.post("/refresh", response_model=dict)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_session)
):
    """刷新访问令牌"""
    
    user_id = verify_token(refresh_data.refresh_token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的刷新令牌"
        )
    
    # 验证用户是否存在且处于活跃状态
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用"
        )
    
    # 生成新的访问令牌
    new_access_token = create_access_token(subject=user_id)
    
    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "expires_in": settings.jwt.access_token_expire_minutes * 60
    }


@router.post("/register", response_model=UserResponse)
async def register(
    register_data: RegisterRequest,
    db: AsyncSession = Depends(get_session)
):
    """用户注册"""
    
    # 检查用户名是否已存在
    stmt = select(User).where(User.username == register_data.username)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 检查邮箱是否已存在
    if register_data.email:
        stmt = select(User).where(User.email == register_data.email)
        result = await db.execute(stmt)
        existing_email = result.scalar_one_or_none()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在"
            )
    
    # 创建新用户
    user = User(
        username=register_data.username,
        email=register_data.email,
        password_hash=get_password_hash(register_data.password),
        full_name=register_data.full_name,
        role="user",  # 默认为普通用户
        is_active=True
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    logger.info("New user registered", user_id=str(user.id), username=user.username)
    
    return UserResponse(
        id=str(user.id),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_session)
) -> User:
    """获取当前用户"""
    
    user_id = verify_token(credentials.credentials)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的访问令牌"
        )
    
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用"
        )
    
    return user


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户信息"""
    return UserResponse(
        id=str(current_user.id),
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_active=current_user.is_active
    )


# 用户管理功能扩展

class UpdateUserRequest(BaseModel):
    """更新用户请求模型"""
    email: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = None


class AdminUpdateUserRequest(BaseModel):
    """管理员更新用户请求模型"""
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserListResponse(BaseModel):
    """用户列表响应模型"""
    users: List[UserResponse]
    total: int
    page: int
    page_size: int


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    update_data: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """更新当前用户信息"""
    try:
        # 检查邮箱是否已存在
        if update_data.email and update_data.email != current_user.email:
            stmt = select(User).where(
                and_(User.email == update_data.email, User.id != current_user.id)
            )
            result = await db.execute(stmt)
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="邮箱已存在"
                )
            current_user.email = update_data.email
        
        # 更新其他字段
        if update_data.full_name is not None:
            current_user.full_name = update_data.full_name
        
        if update_data.password:
            current_user.password_hash = get_password_hash(update_data.password)
        
        await db.commit()
        await db.refresh(current_user)
        
        logger.info(f"User {current_user.username} updated profile")
        
        return UserResponse(
            id=str(current_user.id),
            username=current_user.username,
            email=current_user.email,
            full_name=current_user.full_name,
            role=current_user.role,
            is_active=current_user.is_active
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user profile: {e}")
        raise HTTPException(status_code=500, detail="更新用户信息失败")


@router.get("/users", response_model=dict)
async def get_users(
    page: int = Query(1, description="页码"),
    page_size: int = Query(20, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    role: Optional[str] = Query(None, description="角色过滤"),
    is_active: Optional[bool] = Query(None, description="活跃状态过滤"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取用户列表（仅管理员）"""
    # 检查权限
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问用户列表"
        )
    
    try:
        # 构建查询
        stmt = select(User)
        
        # 添加过滤条件
        filters = []
        
        if search:
            filters.append(
                or_(
                    User.username.ilike(f"%{search}%"),
                    User.email.ilike(f"%{search}%"),
                    User.full_name.ilike(f"%{search}%")
                )
            )
        
        if role:
            filters.append(User.role == role)
        
        if is_active is not None:
            filters.append(User.is_active == is_active)
        
        if filters:
            stmt = stmt.where(and_(*filters))
        
        # 获取总数
        count_stmt = select(func.count(User.id))
        if filters:
            count_stmt = count_stmt.where(and_(*filters))
        
        total_result = await db.execute(count_stmt)
        total = total_result.scalar()
        
        # 分页查询
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size).order_by(User.created_at.desc())
        
        result = await db.execute(stmt)
        users = result.scalars().all()
        
        # 格式化结果
        user_list = [
            UserResponse(
                id=str(user.id),
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active
            )
            for user in users
        ]
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "users": user_list,
                "total": total,
                "page": page,
                "page_size": page_size
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get users: {e}")
        raise HTTPException(status_code=500, detail="获取用户列表失败")


@router.get("/users/{user_id}", response_model=dict)
async def get_user_by_id(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取指定用户信息（仅管理员或本人）"""
    # 检查权限
    if current_user.role != "admin" and str(current_user.id) != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问此用户信息"
        )
    
    try:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        return {
            "code": 200,
            "message": "success",
            "data": UserResponse(
                id=str(user.id),
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user: {e}")
        raise HTTPException(status_code=500, detail="获取用户信息失败")


@router.put("/users/{user_id}", response_model=dict)
async def update_user(
    user_id: str,
    update_data: AdminUpdateUserRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """更新用户信息（仅管理员）"""
    # 检查权限
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅管理员可以更新用户信息"
        )
    
    try:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        # 检查邮箱是否已存在
        if update_data.email and update_data.email != user.email:
            stmt = select(User).where(
                and_(User.email == update_data.email, User.id != user.id)
            )
            result = await db.execute(stmt)
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="邮箱已存在"
                )
            user.email = update_data.email
        
        # 更新其他字段
        if update_data.full_name is not None:
            user.full_name = update_data.full_name
        
        if update_data.role is not None:
            user.role = update_data.role
        
        if update_data.is_active is not None:
            user.is_active = update_data.is_active
        
        if update_data.password:
            user.password_hash = get_password_hash(update_data.password)
        
        await db.commit()
        await db.refresh(user)
        
        logger.info(f"Admin {current_user.username} updated user {user.username}")
        
        return {
            "code": 200,
            "message": "用户信息更新成功",
            "data": UserResponse(
                id=str(user.id),
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user: {e}")
        raise HTTPException(status_code=500, detail="更新用户信息失败")


@router.delete("/users/{user_id}", response_model=dict)
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """删除用户（仅管理员）"""
    # 检查权限
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅管理员可以删除用户"
        )
    
    # 防止删除自己
    if str(current_user.id) == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己"
        )
    
    try:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        await db.delete(user)
        await db.commit()
        
        logger.info(f"Admin {current_user.username} deleted user {user.username}")
        
        return {
            "code": 200,
            "message": "用户删除成功",
            "data": {"user_id": user_id}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user: {e}")
        raise HTTPException(status_code=500, detail="删除用户失败")


@router.get("/stats", response_model=dict)
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取用户统计信息（仅管理员）"""
    # 检查权限
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅管理员可以查看统计信息"
        )
    
    try:
        # 获取用户总数
        total_stmt = select(func.count(User.id))
        total_result = await db.execute(total_stmt)
        total_users = total_result.scalar()
        
        # 获取活跃用户数
        active_stmt = select(func.count(User.id)).where(User.is_active == True)
        active_result = await db.execute(active_stmt)
        active_users = active_result.scalar()
        
        # 获取管理员数
        admin_stmt = select(func.count(User.id)).where(User.role == "admin")
        admin_result = await db.execute(admin_stmt)
        admin_users = admin_result.scalar()
        
        # 获取角色分布
        role_stmt = select(User.role, func.count(User.id)).group_by(User.role)
        role_result = await db.execute(role_stmt)
        role_distribution = {role: count for role, count in role_result.fetchall()}
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "total_users": total_users,
                "active_users": active_users,
                "inactive_users": total_users - active_users,
                "admin_users": admin_users,
                "role_distribution": role_distribution
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get user stats: {e}")
        raise HTTPException(status_code=500, detail="获取统计信息失败")