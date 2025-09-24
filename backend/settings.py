import os
from functools import lru_cache

from pydantic import ConfigDict, PostgresDsn
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    DB_DSN: PostgresDsn = 'postgresql://postgres@localhost:5432/postgres'
    ROOT_PATH: str = "/" + os.getenv("APP_NAME", "")

    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    UPLOAD_DIR: str = "backend/static/documents"
    ALLOWED_EDITOR_FILE_TYPES: list[str]  = ['pdf', 'doc', 'docx']
    ALLOWED_ADMIN_FILE_TYPES: list[str] = ['pdf', 'doc', 'docx', 'csv', 'xlsx', 'xls']
    MAX_FILE_SIZE: int = 50 * 1024 * 1024

    CORS_ALLOW_ORIGINS: list[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    model_config = ConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

    SERVICE_ID: int = os.getenv("SERVICE_ID", -3)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    return settings
