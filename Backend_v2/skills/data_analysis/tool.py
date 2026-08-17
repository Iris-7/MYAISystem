"""
@Description: 数据分析 Skill — Dify API 调用工具
通过 HTTP 请求调用 Dify Workflow API 执行数据分析任务
"""

import httpx
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="dify_tool")


async def call_dify_workflow(query: str, user_id: str = "default") -> str:
    """
    调用 Dify Workflow API
    Dify 接口文档: https://docs.dify.ai/guides/application-orchestrate/workflow
    """
    url = f"{settings.DIFY_BASE_URL}/workflows/run"
    headers = {
        "Authorization": f"Bearer {settings.DIFY_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "inputs": {"query": query},
        "response_mode": "blocking",
        "user": user_id
    }

    logger.info(f"Calling Dify workflow: {query[:50]}...")

    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()

    # Dify Workflow 返回格式: {"task_id": "...", "data": {"outputs": {"text": "..."}}}
    if "data" in data and "outputs" in data["data"]:
        outputs = data["data"]["outputs"]
        # 取 outputs 中第一个文本字段
        if isinstance(outputs, dict):
            for key, value in outputs.items():
                if isinstance(value, str):
                    return value
            return str(outputs)
        return str(outputs)

    logger.warning(f"Unexpected Dify response format: {data}")
    return str(data)
