from functools import lru_cache
from langchain_groq import ChatGroq

from app.config.settings import get_settings

settings = get_settings()
LLM_MODEL = settings.LLM_MODEL
LLM_VISION_MODEL = settings.LLM_VISION_MODEL

@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    return ChatGroq(
        model=LLM_MODEL,
        temperature=0,
        max_retries=2, # If Groq API fails once or twice, LangChain will retry automatically::::;For critical applications,  set max_retries higher (example::, 5) to handle unstable connections, but keep it low for fast failover in real-time systems
    )


@lru_cache(maxsize=1)
def get_vision_llm():
    return ChatGroq(
        model=LLM_VISION_MODEL,
        temperature=0,

        # api_key=settings.GROQ_API_KEY.get_secret_value()
    )    