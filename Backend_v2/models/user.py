"""
@Description: users 表 ORM 模型
"""

from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from core.database import Base


class User(Base):
    """
    用户表 ORM 模型，对应数据库 users 表。
    每个用户可拥有多个会话（conversations），级联删除。
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    status = Column(String(20), default="active")  # 账户状态：active / disabled

    # 一对多关联：用户 → 会话，删除用户时自动清除其所有会话
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
