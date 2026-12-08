from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "TokenOps"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"

    DEBUG: bool = False

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    LITELLM_BASE_URL: str = "http://localhost:4000"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
