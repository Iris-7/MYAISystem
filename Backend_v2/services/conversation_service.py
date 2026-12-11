"""
@Description: 会话服务，管理会话和消息的数据库操作
"""

from typing import List, Dict
from core.database import AsyncSessionLocal
from models.conversation import Conversation, DialogueType
from models.message import Message
from core.logger import get_logger
from sqlalchemy import select
from services.memory_service import ConversationMemoryService

logger = get_logger(service="conversation")


class ConversationService:
    """会话服务，管理会话的创建、消息持久化、查询与删除。"""

    @staticmethod
    def get_conversation_title(message: str, max_length: int = 20) -> str:
        """
        从用户首条消息中截取会话标题。

        Args:
            message: 用户发送的消息内容
            max_length: 标题最大字符数，超出部分截断并追加省略号

        Returns:
            处理后的会话标题字符串
        """
        title = " ".join(message.split())
        if len(title) > max_length:
            title = title[:max_length] + "..."
        return title

    @staticmethod
    async def create_conversation(user_id: int) -> int:
        """
        为指定用户创建一个默认会话。

        Args:
            user_id: 用户 ID

        Returns:
            新创建的会话 ID
        """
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
        """
        将一轮对话（用户消息 + 助手回复）保存到数据库。
        首条消息时自动用用户消息生成会话标题。

        Args:
            user_id: 用户 ID
            conversation_id: 目标会话 ID
            messages: 包含角色与内容的消息列表
            response: 助手生成的回复文本
        """
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                if not conversation:
                    logger.error(f"Conversation {conversation_id} not found")
                    return

                # 查询当前会话已有消息数量，用于判断是否需要更新标题
                stmt = select(Message).where(Message.conversation_id == conversation_id)
                result = await db.execute(stmt)
                messages_count = len(result.all())

                # 从消息列表中提取最后一条用户消息
                user_content = next(
                    (msg["content"] for msg in reversed(messages) if msg["role"] == "user"), ""
                )

                # 会话的第一轮对话：用用户消息自动生成标题
                if messages_count == 0:
                    conversation.title = ConversationService.get_conversation_title(user_content)

                db.add(Message(conversation_id=conversation_id, sender="user", content=user_content))
                db.add(Message(conversation_id=conversation_id, sender="assistant", content=response))
                await db.commit()

            # MySQL 是事实记录，向量记忆属于可降级的派生索引；索引失败不回滚消息。
            await ConversationMemoryService.remember_turn(
                user_id=user_id,
                conversation_id=conversation_id,
                user_content=user_content,
                assistant_content=response,
            )

        except Exception as e:
            logger.error(f"Error saving conversation: {str(e)}", exc_info=True)

    @staticmethod
    async def get_user_conversations(user_id: int) -> List[Dict]:
        """
        获取用户的历史会话列表（排除空会话），按创建时间倒序。

        Args:
            user_id: 用户 ID

        Returns:
            会话摘要字典列表，包含 id、title、created_at 等字段
        """
        async with AsyncSessionLocal() as db:
            stmt = select(Conversation).where(
                Conversation.user_id == user_id,
                Conversation.title != "新会话"  # 过滤掉未产生实际对话的空会话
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
        """
        获取指定会话的全部消息记录，先校验会话归属权。

        Args:
            conversation_id: 会话 ID
            user_id: 请求者用户 ID，用于权限校验

        Returns:
            消息字典列表，按发送时间正序排列

        Raises:
            ValueError: 会话不存在或不属于该用户
        """
        async with AsyncSessionLocal() as db:
            # 校验会话存在性与归属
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
    async def delete_conversation(conversation_id: int, user_id: int | None = None):
        """
        删除指定会话及其关联的消息（依赖 ORM 级联删除）。

        Args:
            conversation_id: 要删除的会话 ID

        Raises:
            ValueError: 会话不存在时抛出
        """
        async with AsyncSessionLocal() as db:
            stmt = select(Conversation).where(Conversation.id == conversation_id)
            if user_id is not None:
                stmt = stmt.where(Conversation.user_id == user_id)
            result = await db.execute(stmt)
            conversation = result.scalar_one_or_none()
            if not conversation:
                raise ValueError(f"Conversation {conversation_id} not found")
            owner_id = conversation.user_id
            await db.delete(conversation)
            await db.commit()
        await ConversationMemoryService.forget_conversation(owner_id, conversation_id)

    @staticmethod
    async def get_last_user_message(conversation_id: int) -> str | None:
        """
        获取指定会话中最后一条用户消息。
        用于审批批准后继续执行。

        Args:
            conversation_id: 会话 ID

        Returns:
            最后一条用户消息内容，如果没有则返回 None
        """
        async with AsyncSessionLocal() as db:
            stmt = (
                select(Message)
                .where(
                    Message.conversation_id == conversation_id,
                    Message.sender == "user"
                )
                .order_by(Message.created_at.desc())
                .limit(1)
            )
            result = await db.execute(stmt)
            message = result.scalar_one_or_none()
            return message.content if message else None
