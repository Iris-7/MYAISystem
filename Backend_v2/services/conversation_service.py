"""
@Description: 会话服务，管理会话和消息的数据库操作
"""

from typing import List, Dict
from core.database import AsyncSessionLocal
from models.conversation import Conversation, DialogueType
from models.message import Message
from core.logger import get_logger
from sqlalchemy import select

logger = get_logger(service="conversation")


class ConversationService:
    @staticmethod
    def get_conversation_title(message: str, max_length: int = 20) -> str:
        title = " ".join(message.split())
        if len(title) > max_length:
            title = title[:max_length] + "..."
        return title

    @staticmethod
    async def create_conversation(user_id: int) -> int:
        async with AsyncSessionLocal() as db:
            conversation = Conversation(
                user_id=user_id,
                title="新会话",
                dialogue_type=DialogueType.NORMAL
            )
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
            logger.info(f"Created new conversation {conversation.id} for user {user_id}")
            return conversation.id

    @staticmethod
    async def save_message(user_id: int, conversation_id: int, messages: List[Dict], response: str):
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                if not conversation:
                    logger.error(f"Conversation {conversation_id} not found")
                    return

                stmt = select(Message).where(Message.conversation_id == conversation_id)
                result = await db.execute(stmt)
                messages_count = len(result.all())

                user_content = next((msg["content"] for msg in messages if msg["role"] == "user"), "")

                if messages_count == 0:
                    conversation.title = ConversationService.get_conversation_title(user_content)

                db.add(Message(conversation_id=conversation_id, sender="user", content=user_content))
                db.add(Message(conversation_id=conversation_id, sender="assistant", content=response))
                await db.commit()

        except Exception as e:
            logger.error(f"Error saving conversation: {str(e)}", exc_info=True)

    @staticmethod
    async def get_user_conversations(user_id: int) -> List[Dict]:
        async with AsyncSessionLocal() as db:
            stmt = select(Conversation).where(
                Conversation.user_id == user_id,
                Conversation.title != "新会话"
            ).order_by(Conversation.created_at.desc())
            result = await db.execute(stmt)
            conversations = result.scalars().all()
            return [
                {
                    "id": c.id,
                    "title": c.title,
                    "created_at": c.created_at.isoformat(),
                    "status": c.status,
                    "dialogue_type": c.dialogue_type.value
                }
                for c in conversations
            ]

    @staticmethod
    async def get_conversation_messages(conversation_id: int, user_id: int) -> List[Dict]:
        async with AsyncSessionLocal() as db:
            stmt = select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            )
            result = await db.execute(stmt)
            conversation = result.scalar_one_or_none()
            if not conversation:
                raise ValueError(f"Conversation {conversation_id} not found")

            stmt = select(Message).where(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at)
            result = await db.execute(stmt)
            messages = result.scalars().all()
            return [
                {
                    "id": m.id,
                    "sender": m.sender,
                    "content": m.content,
                    "created_at": m.created_at.isoformat(),
                    "message_type": m.message_type
                }
                for m in messages
            ]

    @staticmethod
    async def delete_conversation(conversation_id: int):
        async with AsyncSessionLocal() as db:
            stmt = select(Conversation).where(Conversation.id == conversation_id)
            result = await db.execute(stmt)
            conversation = result.scalar_one_or_none()
            if not conversation:
                raise ValueError(f"Conversation {conversation_id} not found")
            await db.delete(conversation)
            await db.commit()
