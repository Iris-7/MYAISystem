"""
@Description: HTTP 请求日志中间件
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from core.logger import get_logger
import time

logger = get_logger(service="http")


class LoggingMiddleware(BaseHTTPMiddleware):
    """HTTP 请求日志中间件，记录每个请求的客户端、方法、路径、状态码和耗时。"""

    async def dispatch(self, request: Request, call_next):
        """
        拦截请求，在响应返回后记录一行访问日志。

        :param request: 当前 HTTP 请求对象
        :param call_next: 后续中间件/路由处理函数
        :return: 原始响应对象
        """
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(
            f"{request.client.host}:{request.client.port} - "
            f"\"{request.method} {request.url.path} HTTP/{request.scope.get('http_version', '1.1')}\" "
            f"{response.status_code} - {process_time:.2f}s"
        )
        return response
