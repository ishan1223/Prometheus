"""Application settings loaded from environment variables."""
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    APP_NAME: str = "Prometheus"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security ---
    SECRET_KEY: str = Field(..., description="Used to sign JWTs. Must be set in production.")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Database ---
    DATABASE_URL: str
    POSTGRES_USER: str = "prometheus"
    POSTGRES_PASSWORD: str = "prometheus_dev_password"
    POSTGRES_DB: str = "prometheus"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    # --- Redis ---
    REDIS_URL: str = "redis://redis:6379/0"

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # --- Logging ---
    LOG_LEVEL: str = "INFO"

    # --- LLM Provider ---
    # auto: gemini if GEMINI_API_KEY set, else anthropic if ANTHROPIC_API_KEY set,
    # else simulated. Override with "anthropic", "gemini", or "simulated".
    LLM_PROVIDER: str = "auto"

    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-sonnet-5"

    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.6-flash"

    LLM_MAX_TOKENS: int = 700
    MAX_DEPARTMENTS_PER_MISSION: int = 3
    MAX_TASKS_PER_DEPARTMENT: int = 2

    # --- Organizational Memory / Vector Search ---
    # "hashing": deterministic local hash embeddings (default, no downloads).
    # "fastembed": local ONNX model (~130MB download on first use).
    EMBEDDING_PROVIDER: str = "hashing"
    QDRANT_URL: str | None = None  # optional; falls back to in-process store when unset
    QDRANT_COLLECTION: str = "prometheus_memory"
    MEMORY_TOP_K: int = 3

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Settings are cached for the lifetime of the process (single source of truth,
    no repeated env parsing on every request)."""
    return Settings()


settings = get_settings()
