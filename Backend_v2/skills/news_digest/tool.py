"""
@Description: 资讯汇总 Skill — 查询 RPA 采集的资讯数据
当前为占位实现，待接入 RPA 数据源
"""

from core.logger import get_logger

logger = get_logger(service="news_tool")


async def get_latest_news(category: str = "all", limit: int = 10) -> list:
    """查询 RPA 采集的最新资讯"""
    # TODO: 接入 RPA 资讯数据库
    logger.info(f"Querying news: category={category}, limit={limit}")
    return []
