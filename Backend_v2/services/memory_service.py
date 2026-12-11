"""基于 ChromaDB 的跨会话语义记忆。"""

import asyncio
import uuid
from pathlib import Path
from typing import Any

from core.config import ROOT_DIR, settings
from core.logger import get_logger

logger = get_logger(service="conversation_memory")


class ConversationMemoryService:
    """延迟加载向量模型和 Chroma，服务不可用时不阻断聊天主链路。"""

    _collection = None
    _embedding_model = None
    _init_lock = asyncio.Lock()

    @classmethod
    async def _ensure_ready(cls) -> bool:
        if not settings.MEMORY_ENABLED:
            return False
        if cls._collection is not None and cls._embedding_model is not None:
            return True
        async with cls._init_lock:
            if cls._collection is not None and cls._embedding_model is not None:
                return True
            try:
                await asyncio.to_thread(cls._initialize_sync)
                return True
            except Exception as exc:
                logger.error(f"Conversation memory initialization failed: {exc}")
                return False

    @classmethod
    def _initialize_sync(cls) -> None:
        import chromadb
        from sentence_transformers import SentenceTransformer

        db_path = Path(settings.CHROMA_DB_PATH)
        if not db_path.is_absolute():
            db_path = ROOT_DIR / db_path
        db_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(db_path))
        cls._collection = client.get_or_create_collection(
            name=settings.MEMORY_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
        cls._embedding_model = SentenceTransformer(settings.MEMORY_EMBEDDING_MODEL)
        logger.info(f"Conversation memory ready at {db_path}")

    @classmethod
    def _embed_sync(cls, texts: list[str]) -> list[list[float]]:
        vectors = cls._embedding_model.encode(texts, normalize_embeddings=True)
        return vectors.tolist()

    @classmethod
    async def remember_turn(
        cls,
        user_id: int,
        conversation_id: int,
        user_content: str,
        assistant_content: str,
    ) -> None:
        if not user_content.strip() or not await cls._ensure_ready():
            return
        document = f"用户：{user_content.strip()}\n助手：{assistant_content.strip()}"
        try:
            embeddings = await asyncio.to_thread(cls._embed_sync, [document])
            await asyncio.to_thread(
                cls._collection.add,
                ids=[str(uuid.uuid4())],
                documents=[document],
                embeddings=embeddings,
                metadatas=[{
                    "user_id": user_id,
                    "conversation_id": conversation_id,
                    "kind": "conversation_turn",
                }],
            )
        except Exception as exc:
            logger.error(f"Failed to store conversation memory: {exc}")

    @classmethod
    async def search(
        cls,
        user_id: int,
        query: str,
        current_conversation_id: int | None = None,
    ) -> list[dict[str, Any]]:
        if not query.strip() or not await cls._ensure_ready():
            return []
        try:
            embeddings = await asyncio.to_thread(cls._embed_sync, [query])
            result = await asyncio.to_thread(
                cls._collection.query,
                query_embeddings=embeddings,
                n_results=settings.MEMORY_TOP_K,
                where={"user_id": user_id},
                include=["documents", "metadatas", "distances"],
            )
            memories = []
            documents = (result.get("documents") or [[]])[0]
            metadatas = (result.get("metadatas") or [[]])[0]
            distances = (result.get("distances") or [[]])[0]
            for document, metadata, distance in zip(documents, metadatas, distances):
                similarity = 1.0 - float(distance)
                if similarity < settings.MEMORY_MIN_SIMILARITY:
                    continue
                memories.append({
                    "content": document,
                    "similarity": round(similarity, 4),
                    "conversation_id": metadata.get("conversation_id"),
                    "is_current_conversation": metadata.get("conversation_id") == current_conversation_id,
                })
            return memories
        except Exception as exc:
            logger.error(f"Failed to search conversation memory: {exc}")
            return []

    @classmethod
    async def forget_conversation(cls, user_id: int, conversation_id: int) -> None:
        if not await cls._ensure_ready():
            return
        try:
            await asyncio.to_thread(
                cls._collection.delete,
                where={"$and": [
                    {"user_id": user_id},
                    {"conversation_id": conversation_id},
                ]},
            )
        except Exception as exc:
            logger.error(f"Failed to delete conversation memory: {exc}")
