"""
@Description: Router Agent — 意图识别与路由
使用 DeepSeek 对用户消息进行五分类意图识别，决定路由到哪个子 Agent
"""

from openai import AsyncOpenAI
from core.config import settings
from core.logger import get_logger
from typing import Dict

logger = get_logger(service="router")

llm_client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL)

INTENT_PROMPT = """你是一个意图分类器。根据用户消息判断其意图，只返回以下类别之一：

- data_analysis：数据分析、图表生成、报表分析、数据查询
- news_query：今日资讯、最新新闻、行业动态、每日简报
- knowledge_qa：技术问题、知识查询、文档查找、学习方法
- image_selection：找图、选图、图片推荐、封面图
- general_chat：闲聊、问候、其他无法归类的对话

用户消息：{message}

只返回类别名，不要返回其他内容。"""


async def router_node(state: Dict) -> Dict:
    """Router 节点：识别用户意图"""
    last_msg = state["messages"][-1]["content"]

    try:
        response = await llm_client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": INTENT_PROMPT.format(message=last_msg)}],
            temperature=0,
            max_tokens=20,
        )
        intent = response.choices[0].message.content.strip().lower()
    except Exception as e:
        logger.error(f"Router LLM error: {e}")
        intent = "general_chat"

    valid_intents = {"data_analysis", "news_query", "knowledge_qa", "image_selection", "general_chat"}
    if intent not in valid_intents:
        logger.warning(f"Unknown intent '{intent}', fallback to general_chat")
        intent = "general_chat"

    state["intent"] = intent
    state["tool_calls"] = []
    logger.info(f"Router classified intent: {intent}")
    return state


def route_intent(state: Dict) -> str:
    """条件路由：根据意图分发到对应子 Agent"""
    mapping = {
        "data_analysis": "data",
        "news_query": "news",
        "knowledge_qa": "knowledge",
        "image_selection": "image",
    }
    return mapping.get(state["intent"], "general")
