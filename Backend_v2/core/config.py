"""
@Description: MYAI Hub 全局配置，从 .env 文件加载
"""

from pydantic_settings import BaseSettings
from pathlib import Path

# 项目根目录为 core/ 的上一级
ROOT_DIR = Path(__file__).parent.parent
ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    """
    全局配置类，所有字段优先从 .env 文件和环境变量中读取。
    包含第三方 API、数据库、Redis、JWT、向量数据库等配置项。
    """

    # DeepSeek
    DEEPSEEK_API_KEY: str
    DEEPSEEK_BASE_URL: str
    DEEPSEEK_MODEL: str

    # Dify 数据分析
    DIFY_BASE_URL: str
    DIFY_API_KEY: str

    # SerpAPI 联网搜索
    SERPAPI_KEY: str
    SEARCH_RESULT_COUNT: int = 10

    # AI 选图程序路径
    IMAGE_TOOL_PATH: str = ""

    # MySQL
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "root"
    DB_NAME: str = "myai_hub"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""

    # JWT
    SECRET_KEY: str = "your-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ChromaDB
    CHROMA_DB_PATH: str = "./chroma_db"
    MEMORY_ENABLED: bool = True
    MEMORY_COLLECTION: str = "conversation_memory"
    MEMORY_EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    MEMORY_TOP_K: int = 15
    MEMORY_MIN_SIMILARITY: float = 0.25

    # Agent 发起的业务数据库操作审批（逗号分隔的 MCP 工具名）
    DB_APPROVAL_REQUIRED_TOOLS: str = "search_news,search_knowledge_base,analyze_data"
    DB_APPROVAL_EXPIRE_MINUTES: int = 15

    # RAG Service
    RAG_SERVICE_URL: str = "http://localhost:8090"

    # MCP Server
    MCP_SERVER_URL: str = "http://localhost:8091"

    @property
    def DATABASE_URL(self) -> str:
        """拼接异步 MySQL 连接字符串。"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def REDIS_URL(self) -> str:
        """拼接 Redis 连接字符串，有密码时自动携带认证信息。"""
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = True


# 全局单例，供其他模块直接引用
settings = Settings()
