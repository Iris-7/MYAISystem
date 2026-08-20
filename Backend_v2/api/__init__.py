"""
@Description: API 路由注册
"""

from fastapi import APIRouter
from .auth import router as auth_router

# 汇总所有子路由，供 main.py 统一挂载
api_router = APIRouter()
api_router.include_router(auth_router, tags=["authentication"])
