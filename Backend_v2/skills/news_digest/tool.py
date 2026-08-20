"""
@Description: 资讯汇总 Skill — 数据库查询工具
根据结构化参数从 new_policy 表查询资讯数据
"""

import aiomysql
from datetime import date
from core.config import settings
from core.logger import get_logger

logger = get_logger(service="news_tool")

VALID_POLICIES = {"物流", "亚马逊", "政策", "行业", "技术", "市场"}


async def query_news(
    keywords: list[str] | None = None,
    policy: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 10,
) -> list[dict]:
    """
    根据结构化参数查询 new_policy 表。

    Args:
        keywords: 标题/正文搜索关键词列表
        policy: 资讯分类筛选
        date_from: 起始日期 YYYY-MM-DD
        date_to: 结束日期 YYYY-MM-DD
        limit: 返回条数上限

    Returns:
        资讯记录字典列表
    """
    # 限制最大返回条数，防止全表扫描
    if limit > 50:
        limit = 50
    #初始化条件列表和参数列表
    conditions = []
    params: list = []

    # 将 policy 合并到关键词列表中进行模糊搜索
    if policy:
        keywords = (keywords or []) + [policy]

    if keywords:
        like_clauses = []
        for kw in keywords:
            like_clauses.append("(title LIKE %s OR content LIKE %s)")
            params.extend([f"%{kw}%", f"%{kw}%"])
        conditions.append(f"({' OR '.join(like_clauses)})")

    if date_from:
        conditions.append("date >= %s")
        params.append(date_from)

    if date_to:
        conditions.append("date <= %s")
        params.append(date_to)

    where_clause = " AND ".join(conditions) if conditions else "1=1"
    sql = (
        f"SELECT policy, link, date, title, content, impact, suggestions "
        f"FROM new_policy WHERE {where_clause} ORDER BY date DESC LIMIT %s"
    )
    params.append(limit)

    logger.info(f"News query SQL: {sql} | params: {params}")
    print(f"\n[DEBUG SQL]\n{sql}\n\n[DEBUG PARAMS]\n{params}")

    conn = await aiomysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        db=settings.DB_NAME,
        charset="utf8mb4",
    )
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(sql, params)
            rows = await cur.fetchall()
    finally:
        conn.close()

    results = []
    for row in rows:
        results.append({
            "policy": row["policy"],
            "link": row["link"],
            "date": row["date"].isoformat() if isinstance(row["date"], date) else str(row["date"]),
            "title": row["title"],
            "content": row["content"],
            "impact": row["impact"],
            "suggestions": row["suggestions"],
        })

    logger.info(f"News query returned {len(results)} records")
    return results
