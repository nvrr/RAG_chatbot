import os

from dotenv import load_dotenv

from app.config.settings import get_settings

load_dotenv()

settings = get_settings()

DATABASE_URL = settings.DATABASE_URL.get_secret_value()

EMBEDDING_MODEL = settings.EMBEDDING_MODEL

LLM_PROVIDER = settings.LLM_PROVIDER

LLM_MODEL = settings.LLM_MODEL

LLM_VISION_MODEL = settings.LLM_VISION_MODEL

# OLLAMA_BASE_URL = os.getenv(
#     "OLLAMA_BASE_URL",
#     "http://localhost:11434"
# )


# LLM_MODEL = os.getenv(
#     "LLM_MODEL",
#     "qwen3:8b"
# )

# 

# LLM_MODEL = os.getenv(
#     "LLM_MODEL",
#     "qwen3:0.6b"
# )


