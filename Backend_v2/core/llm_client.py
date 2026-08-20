"""
@Description: 全局共享 LLM 客户端
所有 Agent 共用同一个 AsyncOpenAI 实例，避免重复创建连接
"""

from openai import AsyncOpenAI
from core.config import settings

llm_client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL)
