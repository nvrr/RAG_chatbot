from langchain_groq import ChatGroq
# from langchain_ollama import ChatOllama

from app.config.rag import LLM_MODEL


# llm = ChatOllama(
#     model=LLM_MODEL,
#     base_url=OLLAMA_BASE_URL,
#     temperature=0,
# )

llm = ChatGroq(
    model=LLM_MODEL,
    temperature=0,
    max_retries=2
)