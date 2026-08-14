"""
@description: 初始化数据库:创建conversation、messages、users表
"""


import asyncio
from core.database import engine, Base
from models import user, conversation, message

async def init_database():
    """初始化数据库，创建所有表"""
    print("开始初始化数据库...")
    try:
        # 异步创建所有表
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("数据库初始化成功！所有表已创建")
    except Exception as e:
        print(f"数据库初始化失败: {str(e)}")
        raise

if __name__ == "__main__":
    asyncio.run(init_database())
