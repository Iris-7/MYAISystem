"""
@Description: 基于 loguru 的统一日志系统
"""

from loguru import logger
import sys
from pathlib import Path

log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# 移除 loguru 默认的 handler，统一自定义输出格式
logger.remove()

# 控制台输出：带颜色高亮，便于开发时快速定位
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <magenta>{extra[service]}</magenta> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

# 全量日志文件：INFO 及以上级别，500MB 自动轮转
logger.add(
    "logs/app.log",
    rotation="500 MB",
    retention="10 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {extra[service]} | {name}:{function}:{line} - {message}",
    level="INFO",
    encoding="utf-8"
)

# 错误日志单独归档：仅 ERROR 及以上级别，保留 30 天
logger.add(
    "logs/error.log",
    rotation="100 MB",
    retention="30 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    level="ERROR",
    encoding="utf-8"
)


def get_logger(service: str):
    """
    获取绑定了服务标识的 logger 实例，日志中会自动携带 service 字段。

    :param service: 服务/模块名称，如 "http"、"chat"
    :return: 绑定了 extra[service] 的 loguru logger
    """
    return logger.bind(service=service)
