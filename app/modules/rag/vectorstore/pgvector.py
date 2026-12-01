from langchain_postgres import PGVector

from app.config.rag import DATABASE_URL
from app.modules.rag.ingestion.embeddings import embedddings

COLLECTION_NAME = "rag_documents"

vectorstore = PGVector(
    embeddings=embedddings,
    collection_name=COLLECTION_NAME,
    connection=DATABASE_URL,
    use_jsonb=True,
)