"""
@Description: 用户服务，用户 CRUD 操作
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from models.user import User
from schemas.user import UserCreate
from core.hashing import get_password_hash, verify_password
from datetime import datetime
from typing import Optional
from core.logger import get_logger

logger = get_logger(service="user_service")


class UserService:
    """用户服务层，封装用户的创建、认证与查询逻辑。"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user(self, user_data: UserCreate) -> User:
        """
        注册新用户。先校验邮箱和用户名唯一性，再写入数据库。

        Args:
            user_data: 包含用户名、邮箱、密码的注册请求体

        Returns:
            创建成功的 User ORM 实例

        Raises:
            ValueError: 邮箱或用户名已存在时抛出
        """
        # 同时检查邮箱和用户名的唯一性
        query = select(User).where(
            or_(User.email == user_data.email, User.username == user_data.username)
        )
        result = await self.db.execute(query)
        existing_user = result.scalar_one_or_none()

        if existing_user:
            if existing_user.email == user_data.email:
                raise ValueError("该邮箱已经被注册！")
            else:
                raise ValueError("用户名已被占用！")

        # 密码哈希后持久化用户记录
        db_user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=get_password_hash(user_data.password)
        )
        self.db.add(db_user)
        await self.db.flush()
        await self.db.refresh(db_user)
        return db_user

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """
        验证用户凭据，成功后更新最后登录时间。

        Args:
            email: 用户邮箱
            password: 明文密码

        Returns:
            认证通过返回 User 实例，失败返回 None
        """
        query = select(User).where(User.email == email)
        result = await self.db.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            logger.warning(f"User not found: {email}")
            return None

        if not verify_password(password, user.password_hash):
            logger.warning(f"Invalid password for user: {email}")
            return None

        # 认证成功，记录最后登录时间
        user.last_login = datetime.utcnow()
        await self.db.flush()
        return user

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据用户 ID 查询用户。"""
        query = select(User).where(User.id == user_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """根据邮箱查询用户。"""
        query = select(User).where(User.email == email)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
