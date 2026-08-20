"""
@Description: Image Agent — AI 选图 Agent
调用本地 AI 选图程序，返回推荐图片
"""

from core.logger import get_logger
from typing import Dict

logger = get_logger(service="image_agent")


async def image_agent_node(state: Dict) -> Dict:
    """
    Image Agent 节点：调用本地 AI 选图程序，返回推荐图片。

    当前为占位实现（Phase 2 待接入 AI 选图程序），
    返回提示信息并回显用户需求描述。

    参数:
        state: 当前全局状态字典
    返回:
        更新后的状态字典
    """
    state["tool_calls"].append({"tool": "image_search", "status": "running"})

    try:
        # TODO: Phase 2 接入 AI 选图程序
        # result = await search_images(query=query, count=3)
        query = state["messages"][-1]["content"]
        state["response"] = f"AI 选图模块尚未接入。请先配置 IMAGE_TOOL_PATH 环境变量。\n\n你的需求是：{query}"
        state["tool_calls"][-1]["status"] = "done"

    except Exception as e:
        logger.error(f"Image agent error: {e}")
        state["response"] = f"选图时出错：{str(e)}"
        state["tool_calls"][-1]["status"] = "error"

    return state
