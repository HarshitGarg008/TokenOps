from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    # Application configuration
    APP_NAME: str = "TokenOps"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Server configuration
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # LiteLLM configuration
    LITELLM_BASE_URL: str = "http://127.0.0.1:4000"
    LITELLM_MASTER_KEY: str = (
        "sk-d8fcb18c8c38129d5ba4d83fa456f7b3a6a538058549c8e139ac9bd578cd2007"
    )

    # Gateway configuration
    GATEWAY_TIMEOUT: int = 60
    GATEWAY_DEFAULT_MODEL: str = "fast-model"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TOKENOPS_DATABASE_URL: str

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ISSUER: str = "tokenops"
    JWT_AUDIENCE: str = "tokenops-api"

    REDIS_URL: str = "redis://127.0.0.1:6379/0"

    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 3600

    RATE_LIMIT_ENABLED: bool = True

    RATE_LIMIT_REQUESTS: int = Field(
        default=60,
        ge=1,
    )

    RATE_LIMIT_WINDOW_SECONDS: int = Field(
        default=60,
        ge=1,
    )

    AUTO_ROUTING_ENABLED: bool = True

    ROUTING_COMPLEX_INPUT_CHARS: int = Field(
        default=2000,
        ge=1,
    )

    ROUTING_LONG_INPUT_CHARS: int = Field(
        default=12000,
        ge=1,
    )

    ROUTING_COMPLEX_OUTPUT_TOKENS: int = Field(
        default=2048,
        ge=1,
    )

    # Knowledge Base / RAG

    RAG_EMBEDDING_MODEL: str = "text-embedding-3-small"

    RAG_EMBEDDING_DIMENSIONS: int = 1536

    RAG_CHUNK_SIZE: int = 500

    RAG_CHUNK_OVERLAP: int = 100

    RAG_TOP_K: int = 5

    RAG_MAX_FILE_SIZE_MB: int = 10

    RAG_MAX_PAGES: int = 200

    RAG_MAX_CHUNKS: int = 5000

    RAG_EMBEDDING_BATCH_SIZE: int = 64

    RAG_EMBEDDING_TIMEOUT: int = 60

    RAG_EMBEDDING_MAX_RETRIES: int = 3

    RAG_EMBEDDING_COST_PER_MILLION_TOKENS: Decimal = Decimal("0.02")

    # RAG retrieval
    RAG_SEARCH_CANDIDATES: int = 20
    RAG_RRF_K: int = 60
    RAG_MAX_CONTEXT_CHARS: int = 16000
    RAG_MAX_QUESTION_LENGTH: int = 2000

    # RAG generation
    RAG_GENERATION_MODEL: str = "smart-model"
    RAG_GENERATION_MAX_TOKENS: int = 1024

    # OpenAI configuration
    OPENAI_API_KEY: str = ""

    OBSERVABILITY_ENABLED: bool = False

    OTEL_SERVICE_NAME: str = "tokenops-backend"

    OTEL_EXPORTER_OTLP_ENDPOINT: str = (
        "http://127.0.0.1:4317"
    )

    OTEL_EXPORTER_OTLP_INSECURE: bool = True

    OTEL_TRACES_SAMPLER: str = "parentbased_traceidratio"

    OTEL_TRACES_SAMPLER_ARG: float = 1.0

    LOG_LEVEL: str = "INFO"

    GRAFANA_ADMIN_PASSWORD: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
