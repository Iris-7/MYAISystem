"""
@Description: 知识问答 Skill — RAG 检索工具
当前为占位实现，待接入 LlamaIndex + ChromaDB
"""

from core.logger import get_logger

logger = get_logger(service="knowledge_tool")


async def search_knowledge(query: str, top_k: int = 5) -> list:
    """RAG 检索知识库"""
    # TODO: 接入 LlamaIndex RAG
    logger.info(f"Searching knowledge base: {query[:50]}...")
    return []
