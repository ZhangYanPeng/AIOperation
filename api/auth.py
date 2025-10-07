"""
简化的认证API路由
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
import hashlib
import json
from datetime import datetime, timedelta

router = APIRouter()

# 模拟用户数据
MOCK_USERS = {
    "admin": {
        "id": "1",
        "username": "admin",
        "password_hash": "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9",  # "admin123"的hash
        "email": "admin@example.com",
        "full_name": "系统管理员",
        "role": "admin",
        "is_active": True
    },
    "user": {
        "id": "2", 
        "username": "user",
        "password_hash": "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f",  # "user123"的hash
        "email": "user@example.com",
        "full_name": "普通用户",
        "role": "user",
        "is_active": True
    }
}

# JWT配置
SECRET_KEY = "your-secret-key-here"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")


class UserResponse(BaseModel):
    """用户响应"""
    id: str = Field(..., description="用户ID")
    username: str = Field(..., description="用户名")
    email: Optional[str] = Field(None, description="邮箱")
    full_name: Optional[str] = Field(None, description="全名")
    role: str = Field(..., description="用户角色")
    is_active: bool = Field(..., description="是否激活")


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str = Field(..., description="访问令牌")
    refresh_token: str = Field(..., description="刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(..., description="过期时间（秒）")
    user: UserResponse = Field(..., description="用户信息")


class RegisterRequest(BaseModel):
    """注册请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    email: Optional[str] = Field(None, description="邮箱")
    full_name: Optional[str] = Field(None, max_length=100, description="全名")


def hash_password(password: str) -> str:
    """哈希密码"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return hash_password(plain_password) == hashed_password


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建访问令牌（简化版）"""
    # 简化版本，返回一个基于用户信息的简单token
    user_data = json.dumps(data, sort_keys=True)
    token = hashlib.sha256(f"{user_data}{SECRET_KEY}".encode()).hexdigest()
    return f"simple_{token}"


@router.post("/login", response_model=LoginResponse)
async def login(login_data: LoginRequest):
    """用户登录"""
    # 查找用户
    user = MOCK_USERS.get(login_data.username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 验证密码
    if not verify_password(login_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户账户已被禁用"
        )
    
    # 生成令牌
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"], "username": user["username"]},
        expires_delta=access_token_expires
    )
    
    refresh_token = create_access_token(
        data={"sub": user["id"], "username": user["username"], "type": "refresh"},
        expires_delta=timedelta(days=7)
    )
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=user["id"],
            username=user["username"],
            email=user["email"],
            full_name=user["full_name"],
            role=user["role"],
            is_active=user["is_active"]
        )
    )


@router.post("/register", response_model=UserResponse)
async def register(register_data: RegisterRequest):
    """用户注册"""
    # 检查用户名是否已存在
    if register_data.username in MOCK_USERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 创建新用户（模拟）
    user_id = str(len(MOCK_USERS) + 1)
    new_user = {
        "id": user_id,
        "username": register_data.username,
        "password_hash": hash_password(register_data.password),
        "email": register_data.email,
        "full_name": register_data.full_name,
        "role": "user",
        "is_active": True
    }
    
    MOCK_USERS[register_data.username] = new_user
    
    return UserResponse(
        id=new_user["id"],
        username=new_user["username"],
        email=new_user["email"],
        full_name=new_user["full_name"],
        role=new_user["role"],
        is_active=new_user["is_active"]
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info():
    """获取当前用户信息"""
    # 简化实现，返回默认用户
    user = MOCK_USERS["admin"]
    return UserResponse(
        id=user["id"],
        username=user["username"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        is_active=user["is_active"]
    )


@router.post("/refresh")
async def refresh_token():
    """刷新令牌"""
    # 简化实现
    access_token = create_access_token(
        data={"sub": "1", "username": "admin"}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }