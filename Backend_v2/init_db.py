"""
@Description: 初始化数据库，创建表结构
运行方式: cd Backend_v2 && python init_db.py
"""

import asyncio
import ssl
import os

# SSL 修复
os.environ['SSL_CERT_FILE'] = __import__('certifi').where()
_original = ssl.create_default_context


def _patched(purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None):
    if cafile is None and capath is None and cadata is None:
        cafile = __import__('certifi').where()
    return _original(purpose, cafile=cafile, capath=capath, cadata=cadata)


ssl.create_default_context = _patched

from core.database import engine, Base
from core.logger import get_logger
import aiomysql
from core.config import settings

logger = get_logger(service="init_db")


async def create_database():
    """创建数据库（如果不存在）"""
    conn = await aiomysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )
    async with conn.cursor() as cur:
        await cur.execute(f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        logger.info(f"Database '{settings.DB_NAME}' ready")
    conn.close()


async def create_tables():
    """创建所有表"""
    # 导入所有模型，确保 Base.metadata 包含它们
    from models import user, conversation, message  # noqa

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("All tables created successfully")


async def main():
    await create_database()
    await create_tables()
    logger.info("Database initialization complete")


if __name__ == "__main__":
    asyncio.run(main())
