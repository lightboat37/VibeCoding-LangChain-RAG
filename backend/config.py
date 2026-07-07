"""应用配置管理 - 基于 pydantic-settings 的环境变量加载"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # 阿里云百炼
    DASHSCOPE_API_KEY: str = "your_api_key_here"

    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production-2024"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24小时

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/app.db"

    # 服务
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True

    # 限流
    RATE_LIMIT_PER_MINUTE: int = 30

    # 文档上传
    MAX_UPLOAD_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./data/uploads"

    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./data/chroma"

    # LLM
    LLM_MODEL: str = "qwen-plus"
    EMBEDDING_MODEL: str = "text-embedding-v3"

    # 分块
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # 压力测试模式
    STRESS_TEST_MODE: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
