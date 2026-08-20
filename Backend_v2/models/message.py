"""
@Description: messages 表 ORM 模型
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from core.database import Base


class Message(Base):
    """
    消息表 ORM 模型，对应数据库 messages 表。
    每条消息属于某个会话，记录发送者、内容和消息类型。
    """

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"))
    sender = Column(String(50), nullable=False)  # 发送者标识，如 "user" 或 "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    message_type = Column(String(20), default="text")  # 消息类型：text / image 等

    conversation = relationship("Conversation", back_populates="messages")
