from functools import lru_cache
from langchain_groq import ChatGroq

from app.config.settings import get_settings

settings = get_settings()
LLM_MODEL = settings.LLM_MODEL

@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    return ChatGroq(
        model=LLM_MODEL,
        temperature=0,
        max_retries=2,
    )