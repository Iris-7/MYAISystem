"""
@Description: 知识问答 Skill — RAG 检索工具
通过 HTTP 调用独立的 RAG 微服务进行向量检索
"""

import httpx
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="knowledge_tool")


async def search_knowledge(query: str, top_k: int = 5) -> list[dict]:
    """
    调用 RAG 服务检索知识库，返回与查询最相关的文档片段。

    Args:
        query: 用户提出的问题或检索关键词
        top_k: 返回的最相关文档数量

    Returns:
        相关文档片段列表，每个包含 text、score、metadata
    """
    logger.info(f"Searching knowledge base: {query[:50]}...")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.RAG_SERVICE_URL}/api/search",
                params={"query": query, "top_k": top_k},
            )

            if resp.status_code != 200:
                logger.error(f"RAG service error: {resp.status_code} - {resp.text}")
                return []

            data = resp.json()
            results = data.get("results", [])
            logger.info(f"RAG search returned {len(results)} results")
            return results

    except httpx.ConnectError:
        logger.error(f"RAG service unavailable at {settings.RAG_SERVICE_URL}")
        return []
    except Exception as e:
        logger.error(f"RAG search failed: {e}")
        return []


async def list_documents() -> list[str]:
    """列出知识库中所有文档。"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{settings.RAG_SERVICE_URL}/api/documents")
            if resp.status_code == 200:
                return resp.json().get("documents", [])
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
    return []
