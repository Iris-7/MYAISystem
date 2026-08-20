"""
@Description: conversations 表 ORM 模型
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func, Enum
from sqlalchemy.orm import relationship
from core.database import Base
import enum


class DialogueType(enum.Enum):
    """对话类型枚举，标识会话所使用的 AI 能力通道。"""

    NORMAL = "普通对话"
    DATA_ANALYSIS = "数据分析"
    NEWS_QUERY = "资讯查询"
    KNOWLEDGE_QA = "知识问答"
    IMAGE_SELECTION = "AI选图"


class Conversation(Base):
    """
    会话表 ORM 模型，对应数据库 conversations 表。
    属于某个用户，包含多条消息；删除用户时会级联删除会话。
    """

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    status = Column(String(20), default="ongoing")  # 会话状态：ongoing / closed
    dialogue_type = Column(Enum(DialogueType), nullable=False)

    user = relationship("User", back_populates="conversations")
    # 一对多关联：会话 → 消息，删除会话时自动清除其所有消息
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
