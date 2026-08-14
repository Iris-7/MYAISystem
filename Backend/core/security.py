"""
@description: 创建用户令牌（通过JWT实现用户认证），以及获取已有用户的令牌及数据库会话信息

（JSON Web Token）是一种用于在网络上安全传输信息的开放标准（RFC 7519），通常被用于身份验证和授权机制13。简单来说，它是一种紧凑、自包含的令牌（Token），用于在各方之间作为 JSON 对象安全地传递声明信息
用户登录成功后，服务器会生成一个 JWT 并返回给客户端。客户端将其保存在本地，之后的每次请求都会携带该 JWT。服务器接收到请求后，验证 JWT 的签名和有效性，从而判断用户身份并授予相应的访问权限

"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from core.config import settings
from services.user_service import UserService
from core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """
    创建访问令牌的函数
    参数:
            data (dict): 要编码到令牌中的数据
        expires_delta (Optional[timedelta]): 令牌的过期时间，可选参数
    返回:
        str: 编码后的JWT令牌
    """
    # 创建要编码的数据副本，避免修改原始数据
    to_encode = data.copy()
    # 检查是否提供了过期时间
    if expires_delta:
        # 如果提供了过期时间，则使用提供的过期时间
        expire = datetime.utcnow() + expires_delta
    else:
        # 如果没有提供过期时间，则默认15分钟后过期
        expire = datetime.utcnow() + timedelta(minutes=15)
    # 将过期时间添加到要编码的数据中
    to_encode.update({"exp": expire})
    # 使用密钥和算法对数据进行编码，生成JWT令牌
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    # 返回编码后的JWT令牌
    return encoded_jwt

# 获取当前用户的信息:令牌
async def get_current_user(
        token: str = Depends(oauth2_scheme),  # 使用oauth2_scheme依赖获取token
        db: AsyncSession = Depends(get_db)  # 使用get_db依赖获取数据库会话
):
    """
    获取当前用户信息的异步函数
    参数:
        token: 从请求头中获取的JWT令牌
        db: 异步数据库会话
    返回:
        当前用户对象
    异常:
        HTTPException: 当令牌无效或用户不存在时抛出401未授权异常
    """
    # 创建凭证异常对象，用于令牌验证失败时返回
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,  # 设置HTTP状态码为401未授权
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user_service = UserService(db)
    user = await user_service.get_user_by_email(email)
    if user is None:
        raise credentials_exception
    return user 