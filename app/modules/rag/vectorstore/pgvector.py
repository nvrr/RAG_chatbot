from langchain_postgres import PGVector
from functools import lru_cache
from app.config.settings import get_settings

from app.modules.rag.ingestion.embeddings import get_embeddings

settings = get_settings()

# COLLECTION_NAME = "rag_documents"
COLLECTION_NAME = settings.COLLECTION_NAME
DATABASE_URL = settings.DATABASE_URL.get_secret_value()

@lru_cache(maxsize=1)
def get_vectorstore():

    embeddings = get_embeddings()

    return PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=DATABASE_URL,
        use_jsonb=True,
    )