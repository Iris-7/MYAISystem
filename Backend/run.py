"""
@description: 启动后端服务
"""
import ssl
import os

# 修复 Windows 证书存储损坏导致的 SSL 错误
os.environ['SSL_CERT_FILE'] = __import__('certifi').where()

_original_create_default_context = ssl.create_default_context

def _patched_create_default_context(purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None):
    if cafile is None and capath is None and cadata is None:
        cafile = __import__('certifi').where()
    return _original_create_default_context(purpose, cafile=cafile, capath=capath, cadata=cadata)

ssl.create_default_context = _patched_create_default_context

import uvicorn
from core.logger import get_logger
import os
from pathlib import Path

logger = get_logger(service="server")  # 获取app.core.logger日志记录器，这样可以全局记录日志


def start_server():
    # 确保工作目录正确 切换到 run.py 所在目录（llm_backend）
    os.chdir(Path(__file__).parent)

    logger.info("Starting server...")  # 打印启动服务器的信息
    logger.info(f"Working directory: {os.getcwd()}")

    logger.info("Server is running on http://0.0.0.0:8888")  # 打印服务器运行地址

    # 启动服务器 监听所有 IP 地址 8888 端口
    uvicorn.run(
        "main:app",  # 使用模块路径自定义的 main.py 中的 app 实例（如："api:application",  # 从 api.py 导入 application实例）
        host="0.0.0.0",
        port=8888,
        access_log=False,
        log_level="info",
        reload=True  # 开发模式下启用热重载
    )


if __name__ == "__main__":
    start_server()