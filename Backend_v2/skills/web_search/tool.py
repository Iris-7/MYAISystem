"""
@Description: 联网搜索 Skill — SerpAPI 搜索工具
基于 SerpAPI 执行 Google 搜索，返回结构化搜索结果
"""

import httpx
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="web_search_tool")


async def web_search(query: str, num: int | None = None) -> str:
    """
    通过 SerpAPI 执行 Google 搜索。

    Args:
        query: 搜索关键词
        num: 返回结果数量，默认使用配置中的 SEARCH_RESULT_COUNT

    Returns:
        格式化的搜索结果文本，包含标题、链接和摘要
    """
    count = num or settings.SEARCH_RESULT_COUNT
    logger.info(f"Web search: query='{query}', num={count}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                "https://serpapi.com/search",
                params={
                    "q": query,
                    "api_key": settings.SERPAPI_KEY,
                    "engine": "google",
                    "num": count,
                    "hl": "zh-cn",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        organic = data.get("organic_results", [])
        if not organic:
            return f"搜索「{query}」未找到相关结果。"

        items = []
        for i, item in enumerate(organic, 1):
            title = item.get("title", "无标题")
            link = item.get("link", "")
            snippet = item.get("snippet", "无摘要")
            items.append(f"[{i}] {title}\n    链接: {link}\n    摘要: {snippet}")

        result = (
            f"搜索关键词: {query}\n"
            f"共找到 {len(items)} 条结果:\n\n"
            + "\n\n".join(items)
        )
        logger.info(f"Web search completed: {len(items)} results")
        return result

    except httpx.TimeoutException:
        logger.error("Web search timeout")
        return "搜索请求超时，请稍后重试。"
    except httpx.HTTPStatusError as e:
        logger.error(f"Web search HTTP error: {e.response.status_code}")
        return f"搜索请求失败 (HTTP {e.response.status_code})"
    except Exception as e:
        logger.error(f"Web search error: {e}")
        return f"搜索过程中出错: {e}"
