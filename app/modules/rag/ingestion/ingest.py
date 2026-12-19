
from pathlib import Path

from sqlalchemy import text

from app.modules.rag.ingestion.loaders.documents_loader import load_documents
from app.modules.rag.vectorstore.pgvector import get_vectorstore


vectorstore  = get_vectorstore()

def create_vector_store(chunks):
    """Store document chunks in PostgreSQL using PGVector"""

    print("Adding document embeddings to PostgreSQL...")

    # Add chunks to the existing vector store
    vectorstore.add_documents(chunks)

    print("--- Finished storing documents ---")

    print(f"Successfully added {len(chunks)} chunks to PostgreSQL")

    return vectorstore


def ingest_documents():

    print("=== RAG Document Ingestion Pipeline ===")

    # Check existing embeddings
    with vectorstore._engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM langchain_pg_embedding
                WHERE collection_id = (
                    SELECT uuid
                    FROM langchain_pg_collection
                    WHERE name = :collection_name
                )
            """),
            {"collection_name": "rag_documents"}
        )

        existing_count = result.scalar()

    print(f"Existing embeddings: {existing_count}")

    if existing_count > 0:
        print("Vector store already contains embeddings.")
        return vectorstore

    # Find supported documents
    # path to work regardless of where you run the script, use a path relative to the project root:
    # For your current folder structure, parents[4] assumes the ingestion file is:
    # app/modules/rag/ingestion/ingest.py
    BASE_DIR = Path(__file__).resolve().parents[4]
    documents_path = BASE_DIR / "documents"

    supported_extensions = {
        ".pdf", ".txt", ".docx", ".pptx",
        ".xlsx", ".html", ".htm", ".md", ".csv"
    }

    all_documents = []

    for file_path in documents_path.iterdir():

        if file_path.is_file() and file_path.suffix.lower() in supported_extensions:

            documents = load_documents(str(file_path))

            all_documents.extend(documents)

    if not all_documents:
        print("No supported documents found.")
        return vectorstore

    # Store all chunks
    print(f"Total chunks: {len(all_documents)}")

    vectorstore.add_documents(all_documents)

    print("Ingestion completed successfully!")

    return vectorstore
   

if __name__ == "__main__":
    ingest_documents()




