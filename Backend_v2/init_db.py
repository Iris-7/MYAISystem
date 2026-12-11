"""
@Description: 初始化数据库，创建表结构
运行方式: cd Backend_v2 && python init_db.py
"""

import asyncio
import ssl
import os

# 修复 Windows 下 SSL 证书信任链缺失问题
os.environ['SSL_CERT_FILE'] = __import__('certifi').where()
_original = ssl.create_default_context


def _patched(purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None):
    """替换标准库的 SSL 上下文创建函数，确保默认使用 certifi 证书。"""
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
    """
    创建数据库（若不存在）。
    直接通过 aiomysql 连接 MySQL 实例执行 DDL，不依赖 ORM 引擎。
    """
    conn = await aiomysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )
    async with conn.cursor() as cur:
        await cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` "
            f"DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        logger.info(f"Database '{settings.DB_NAME}' ready")
    conn.close()


async def create_tables():
    """
    通过 SQLAlchemy metadata 创建所有 ORM 模型对应的数据表。
    必须先导入全部模型，使 Base.metadata 收集到完整的表定义。
    """
    from models import user, conversation, message, new_policy, db_operation_approval  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("All tables created successfully")


async def main():
    """执行完整的数据库初始化流程：先建库，再建表。"""
    await create_database()
    await create_tables()
    logger.info("Database initialization complete")


if __name__ == "__main__":
    asyncio.run(main())
