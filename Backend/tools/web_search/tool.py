"""
@Description: 联网搜索工具实现
基于 SerpAPI 实现联网搜索功能，继承 BaseTool 基类。
当 LLM 判断需要联网获取信息时，会调用此工具执行搜索，
搜索结果会作为上下文传回给 LLM 生成最终回答。
"""

import requests
from typing import Dict, Any
from tools.base import BaseTool
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="web_search_tool")


class WebSearchTool(BaseTool):
    """
    联网搜索工具。
    使用 SerpAPI（Google 搜索引擎代理）进行网络搜索，
    返回结构化的搜索结果供 LLM 参考。
    """

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "通过互联网搜索获取最新信息。当用户的问题涉及实时新闻、最新技术、"
            "当前事件、产品价格等需要联网查询的内容时使用此工具。"
            "输入搜索关键词，返回相关的搜索结果摘要。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词，应简洁准确地描述要搜索的内容",
                },
                "num_results": {
                    "type": "integer",
                    "description": "返回的搜索结果数量，默认为配置中的数量",
                    "default": settings.SEARCH_RESULT_COUNT,
                },
            },
            "required": ["query"],
        }

    async def execute(self, query: str, num_results: int = None) -> str:
        """
        执行联网搜索。
        Args:
            query: 搜索关键词
            num_results: 返回结果数量，默认使用 .env 中的 SEARCH_RESULT_COUNT
        Returns:
            格式化的搜索结果字符串，包含标题、链接和摘要
        """
        num = num_results or settings.SEARCH_RESULT_COUNT
        logger.info(f"Web search: query='{query}', num_results={num}")

        try:
            params = {
                "q": query,
                "api_key": settings.SERPAPI_KEY,
                "num": num,
                "engine": "google",
            }

            response = requests.get(
                "https://serpapi.com/search",
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            # 提取 organic_results（自然搜索结果）
            organic_results = data.get("organic_results", [])

            if not organic_results:
                return f"搜索 '{query}' 未找到相关结果。"

            # 格式化搜索结果
            formatted_results = []
            for i, item in enumerate(organic_results, 1):
                title = item.get("title", "无标题")
                link = item.get("link", "")
                snippet = item.get("snippet", "无摘要")
                formatted_results.append(
                    f"[{i}] {title}\n    链接: {link}\n    摘要: {snippet}"
                )

            result_text = (
                f"搜索关键词: {query}\n"
                f"共找到 {len(formatted_results)} 条结果:\n\n"
                + "\n\n".join(formatted_results)
            )

            logger.info(f"Web search completed: {len(formatted_results)} results")
            return result_text

        except requests.exceptions.Timeout:
            logger.error("Web search timeout")
            return "搜索请求超时，请稍后重试。"
        except requests.exceptions.RequestException as e:
            logger.error(f"Web search request error: {str(e)}")
            return f"搜索请求失败: {str(e)}"
        except Exception as e:
            logger.error(f"Web search error: {str(e)}")
            return f"搜索过程中出错: {str(e)}"
