"""
@Description: 用户相关 Pydantic Schema
"""

from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """用户基础字段，作为其他 Schema 的父类复用。"""
    username: str
    email: EmailStr


class UserCreate(UserBase):
    """用户注册请求体，在基础字段上增加密码。"""
    password: str


class UserLogin(BaseModel):
    """用户登录请求体，仅需邮箱和密码。"""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """用户信息响应体，包含完整的账户状态与时间戳。"""
    id: int
    status: str
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True  # 支持从 ORM 模型直接序列化


class Token(BaseModel):
    """JWT 令牌响应体。"""
    access_token: str
    token_type: str = "bearer"
