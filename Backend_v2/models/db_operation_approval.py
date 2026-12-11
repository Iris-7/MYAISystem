"""Agent 发起的业务数据库操作审批记录。"""

from sqlalchemy import Column, DateTime, Integer, JSON, String, Text, func

from core.database import Base


class DatabaseOperationApproval(Base):
    __tablename__ = "database_operation_approvals"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    conversation_id = Column(Integer, nullable=False, index=True)
    tool_name = Column(String(100), nullable=False)
    operation_type = Column(String(30), nullable=False)
    operation_args = Column(JSON, nullable=False)
    fingerprint = Column(String(64), nullable=False, index=True)
    description = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)
    decision_note = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    decided_at = Column(DateTime, nullable=True)
    executed_at = Column(DateTime, nullable=True)
