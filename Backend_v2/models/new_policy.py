"""
@Description: new_policy 表 ORM 模型 — 每日资讯数据
"""

from sqlalchemy import Column, String, Date, Text
from core.database import Base


class NewPolicy(Base):
    __tablename__ = "new_policy"

    policy = Column(String(50), primary_key=True)
    link = Column(String(500))
    date = Column(Date, primary_key=True)
    title = Column(String(500))
    content = Column(Text)
    impact = Column(Text)
    suggestions = Column(Text)
