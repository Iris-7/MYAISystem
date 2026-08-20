"""
@Description: 数据分析 Skill — Dify API 调用工具
通过 HTTP 请求调用 Dify Chat Messages API 执行数据分析任务
"""

import httpx
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="dify_tool")


async def call_dify_workflow(query: str, user_id: str = "default") -> str:
    """
    调用 Dify 对话型应用 API，以阻塞模式发送查询并获取分析结果。

    Args:
        query: 用户提交的数据分析查询文本
        user_id: Dify 侧的用户标识，默认 "default"

    Returns:
        Dify 返回的分析结果文本；若响应格式异常则返回原始 JSON 字符串
    """
    url = f"{settings.DIFY_BASE_URL}/chat-messages"
    headers = {
        "Authorization": f"Bearer {settings.DIFY_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "inputs": {},
        "query": query,
        "response_mode": "blocking",   # 阻塞模式，等待完整结果后一次返回
        "user": user_id,
        "conversation_id": ""          # 空字符串表示新建对话
    }

    logger.info(f"Calling Dify chat-messages: {query[:50]}...")

    async with httpx.AsyncClient() as client: # 异步客户端，用于发送 HTTP 请求
        # 发送 POST 请求，等待响应，超时 120 秒
        response = await client.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()

    # Dify Chat Messages 标准返回: {"answer": "...", "conversation_id": "...", ...}
    if "answer" in data:
        return data["answer"]

    # 非标准响应格式，记录警告并降级返回
    logger.warning(f"Unexpected Dify response format: {data}")
    return str(data)
