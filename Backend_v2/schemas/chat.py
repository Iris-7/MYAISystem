"""
@Description: 对话相关 Pydantic Schema
"""

from pydantic import BaseModel
from typing import Optional, List, Dict


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int
    conversation_id: int


class ConversationCreateRequest(BaseModel):
    user_id: int
