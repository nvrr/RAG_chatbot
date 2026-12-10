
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

    # vecorstore collecion name
    COLLECTION_NAME:str = "rag_documents"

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


    # Authentication
    JWT_SECRET_KEY: SecretStr
    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 7200
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # reset-token expiry
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 15

    FRONTEND_URL: str



    RAZORPAY_KEY_ID: SecretStr
    RAZORPAY_KEY_SECRET: SecretStr

    RAZORPAY_WEBHOOK_SECRET: SecretStr

@lru_cache
def get_settings() -> Settings:
    return Settings()
