"""
@Description: 联网搜索工具包
提供基于 SerpAPI 的网络搜索功能，供 LLM 在需要时调用。
"""

from tools.web_search.tool import WebSearchTool
from tools.web_search.prompts import SYSTEM_PROMPT, SEARCH_RESULT_INTEGRATION_PROMPT

__all__ = ["WebSearchTool", "SYSTEM_PROMPT", "SEARCH_RESULT_INTEGRATION_PROMPT"]
