"""
@Description: News Agent — 资讯汇总 Agent
查询 RPA 采集的资讯数据，用 LLM 生成摘要简报
"""

from core.logger import get_logger
from typing import Dict

logger = get_logger(service="news_agent")


async def news_agent_node(state: Dict) -> Dict:
    """News Agent 节点：查询资讯并生成简报"""
    state["tool_calls"].append({"tool": "news_query", "status": "running"})

    try:
        # TODO: Phase 2 接入 RPA 资讯数据库
        # articles = await get_latest_news(limit=10)
        state["response"] = "资讯模块尚未接入 RPA 数据源。请先配置 RPA 采集任务并将数据写入数据库。"
        state["tool_calls"][-1]["status"] = "done"

    except Exception as e:
        logger.error(f"News agent error: {e}")
        state["response"] = f"查询资讯时出错：{str(e)}"
        state["tool_calls"][-1]["status"] = "error"

    return state
