"""
@Description: 异步数据库引擎、会话工厂、基类
"""

import logging
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from core.config import settings

# 屏蔽 SQLAlchemy 引擎层的冗余日志
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=5,
    max_overflow=10
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False  # 提交后不立即过期，避免异步场景下的隐式刷新
)

Base = declarative_base()


async def get_db():
    """
    FastAPI 依赖注入用的异步数据库会话生成器。
    正常结束时自动提交，异常时回滚，最终关闭会话。

    :yields: AsyncSession — 异步数据库会话实例
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
