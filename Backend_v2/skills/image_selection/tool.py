"""
@Description: AI 选图 Skill — 调用本地选图程序
当前为占位实现，待配置 IMAGE_TOOL_PATH
"""

import subprocess
import json
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="image_tool")


async def search_images(query: str, count: int = 3, style: str = "general") -> dict:
    """调用本地 AI 选图程序"""
    if not settings.IMAGE_TOOL_PATH:
        return {"error": "IMAGE_TOOL_PATH 未配置", "results": []}

    try:
        result = subprocess.run(
            [settings.IMAGE_TOOL_PATH, "--query", query, "--count", str(count), "--style", style],
            capture_output=True, text=True, timeout=30
        )
        return json.loads(result.stdout)
    except Exception as e:
        logger.error(f"Image tool error: {e}")
        return {"error": str(e), "results": []}
