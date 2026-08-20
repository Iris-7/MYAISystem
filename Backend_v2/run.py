"""
@Description: MYAI Hub 服务启动脚本
"""

import ssl
import os

# 修复 Windows 下 SSL 证书信任链缺失问题，将 certifi 的 CA 包设为默认
os.environ['SSL_CERT_FILE'] = __import__('certifi').where()

_original_create_default_context = ssl.create_default_context


def _patched_create_default_context(purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None):
    """替换标准库的 SSL 上下文创建函数，确保默认使用 certifi 证书。"""
    if cafile is None and capath is None and cadata is None:
        cafile = __import__('certifi').where()
    return _original_create_default_context(purpose, cafile=cafile, capath=capath, cadata=cadata)


ssl.create_default_context = _patched_create_default_context

import uvicorn
from core.logger import get_logger
from pathlib import Path

logger = get_logger(service="server")

PORT = 8889


def start_server():
    """启动 Uvicorn 开发服务器，监听 8889 端口并开启热重载。"""
    os.chdir(Path(__file__).parent)  # 确保工作目录为项目根目录
    logger.info("Starting MYAI Hub server...")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info(f"Server is running on http://0.0.0.0:{PORT}")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT,
        access_log=False,
        log_level="info",
        reload=True  # 开发环境开启热重载
    )


if __name__ == "__main__":
    start_server()
