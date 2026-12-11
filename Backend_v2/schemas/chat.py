"""
@Description: 对话相关 Pydantic Schema
"""

from pydantic import BaseModel
from typing import Optional, List, Dict


class ChatRequest(BaseModel):
    """聊天请求体，承载对话消息与上下文标识。"""
    messages: List[Dict[str, str]]  # 历史消息列表，每条包含 role 和 content
    user_id: int                    # 发起请求的用户 ID
    conversation_id: int            # 所属会话 ID


class ConversationCreateRequest(BaseModel):
    """创建新会话的请求体。"""
    user_id: int


class ApprovalDecisionRequest(BaseModel):
    """人工审批数据库操作。"""
    user_id: int
    approved: bool
    note: Optional[str] = None
