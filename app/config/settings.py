
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: SecretStr

    # Embeddings
    EMBEDDING_MODEL: str = "BAAI/bge-m3"

    # LLM configuration
    LLM_PROVIDER: str = "groq"
    LLM_MODEL: str = "openai/gpt-oss-20b"
    LLM_VISION_MODEL: str = "qwen/qwen3.8-27b"

    # LLM API keys
    GOOGLE_API_KEY: SecretStr | None = None
    CO_API_KEY: SecretStr | None = None
    GROQ_API_KEY: SecretStr | None = None

    # Email verification
    OTP_SECRET: SecretStr
    RESEND_API_KEY: SecretStr
    EMAIL_FROM: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
