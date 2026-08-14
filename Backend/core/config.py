"""
@Description: 设置了项目里面使用哪个LLM模型。env是配置了这些参数的值，不能公开暴露。
"""

from pydantic_settings import BaseSettings
from enum import Enum
from pathlib import Path

# 获取项目根目录
ROOT_DIR = Path(__file__).parent.parent
ENV_FILE = ROOT_DIR / ".env"


class ServiceType(str, Enum):
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"


class Settings(BaseSettings):
    """
    声明式配置类:
    Settings 继承自 BaseSettings，通过类属性声明需要的配置项（如 DEEPSEEK_API_KEY, DB_HOST）
    Pydantic 会自动识别这些属性，并尝试从多个来源获取值
    环境变量加载优先级（Pydantic 按以下顺序查找）：
    命令行参数（最高优先级）
    系统环境变量（如 Windows 的环境变量）
    .env 文件（由 env_file 指定）
    默认值（代码中定义的默认值，如 SEARCH_RESULT_COUNT: int = 3）
    内部 Config 类的作用
    作为 BaseSettings 的元配置，控制加载行为
    env_file 指定从哪个文件读取环境变量
    case_sensitive=True 要求环境变量名称必须严格匹配（如 DB_HOST ≠ db_host）
    """
    # Deepseek settings
    DEEPSEEK_API_KEY: str
    DEEPSEEK_BASE_URL: str
    DEEPSEEK_MODEL: str

    # Vision Model settings (独立配置)
    VISION_API_KEY: str
    VISION_BASE_URL: str
    VISION_MODEL: str

    # Ollama settings
    OLLAMA_BASE_URL: str
    OLLAMA_CHAT_MODEL: str
    OLLAMA_REASON_MODEL: str
    OLLAMA_EMBEDDING_MODEL: str
    OLLAMA_AGENT_MODEL: str
    # Service selection
    CHAT_SERVICE: ServiceType = ServiceType.DEEPSEEK
    REASON_SERVICE: ServiceType = ServiceType.OLLAMA
    AGENT_SERVICE: ServiceType = ServiceType.DEEPSEEK

    # Search settings
    SERPAPI_KEY: str
    SEARCH_RESULT_COUNT: int = 3

    # Database settings
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    # Neo4j settings
    NEO4J_URL: str = "bolt://localhost:7687"
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    NEO4J_DATABASE: str = "neo4j"

    # JWT settings
    SECRET_KEY: str = "your-secret-key"  # 在生产环境中使用安全的密钥
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Redis settings
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    REDIS_CACHE_EXPIRE: int = 3600
    REDIS_CACHE_THRESHOLD: float = 0.8

    # Embedding settings
    EMBEDDING_TYPE: str = "ollama"  # ollama 或 sentence_transformer
    EMBEDDING_MODEL: str = "bge-m3"  # ollama embedding模型
    EMBEDDING_THRESHOLD: float = 0.90  # 语义相似度阈值

    # GraphRAG settings
    GRAPHRAG_PROJECT_DIR: str = "llm_backend/app/graphrag"  # GraphRAG项目目录
    GRAPHRAG_DATA_DIR: str = "data"  # 数据目录名称
    GRAPHRAG_QUERY_TYPE: str = "local"  # 查询类型
    GRAPHRAG_RESPONSE_TYPE: str = "text"  # 响应类型
    GRAPHRAG_COMMUNITY_LEVEL: int = 3  # 社区级别
    GRAPHRAG_DYNAMIC_COMMUNITY: bool = False  # 是否动态选择社区

    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def REDIS_URL(self) -> str:
        """构建Redis URL"""
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def NEO4J_CONN_URL(self) -> str:
        """构建Neo4j连接URL"""
        return f"{self.NEO4J_URL}"


    class Config:
        """
        配置环境变量加载，当创建 Settings() 实例时（第109行），Pydantic 会自动从 .env 文件中读取配置，并按照这些规则解析环境变量，映射到 Settings 类的属性中
        工作机制：基于 Pydantic BaseSettings 的工作机制，核心原理是声明式配置 + 自动环境变量注入：
        """
        env_file = str(ENV_FILE)  # 使用绝对路径
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()