"""
@Description: General Agent — 普通对话兜底
当 Router 无法识别意图时，直接使用 DeepSeek 进行普通对话
"""

from openai import AsyncOpenAI
from core.config import settings
from core.logger import get_logger
from typing import Dict

logger = get_logger(service="general_agent")

llm_client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL)

SYSTEM_PROMPT = """你是 MYAI Hub 智能助手，一个多功能的 AI 效率工作台。
你可以帮助用户进行数据分析、查询资讯、知识问答、AI 选图等任务。
请用简洁专业的中文回答用户的问题。"""


async def general_agent_node(state: Dict) -> Dict:
    """General Agent 节点：普通对话"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + state["messages"]

    try:
        response = await llm_client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=messages,
            temperature=0.7,
        )
        state["response"] = response.choices[0].message.content
    except Exception as e:
        logger.error(f"General agent error: {e}")
        state["response"] = f"抱歉，生成回复时出错：{str(e)}"

    return state
