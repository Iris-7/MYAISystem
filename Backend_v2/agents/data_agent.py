"""
@Description: Data Agent — 数据分析 Agent
通过调用 Dify API 执行数据分析任务，将结果格式化后返回
"""

from skills.data_analysis.tool import call_dify_workflow
from skills.data_analysis.prompts import DATA_ANALYSIS_SYSTEM
from openai import AsyncOpenAI
from core.config import settings
from core.logger import get_logger
from typing import Dict
import json

logger = get_logger(service="data_agent")

llm_client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL)


async def data_agent_node(state: Dict) -> Dict:
    """Data Agent 节点：调用 Dify 数据分析"""
    query = state["messages"][-1]["content"]
    user_id = state.get("user_id", 0)

    state["tool_calls"].append({"tool": "dify_analyze", "status": "running"})

    try:
        # 调用 Dify Workflow API
        dify_result = await call_dify_workflow(query=query, user_id=str(user_id))

        # 用 LLM 解读 Dify 返回的分析结果
        response = await llm_client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": DATA_ANALYSIS_SYSTEM},
                {"role": "user", "content": f"用户请求：{query}\n\nDify 分析结果：\n{dify_result}"},
            ],
            temperature=0.3,
        )
        state["response"] = response.choices[0].message.content
        state["tool_calls"][-1]["status"] = "done"

    except Exception as e:
        logger.error(f"Data agent error: {e}")
        state["response"] = f"数据分析时出错：{str(e)}"
        state["tool_calls"][-1]["status"] = "error"

    return state
