
from sqlalchemy import text

from app.modules.rag.ingestion.loaders.pdf_loader import load_pdf
from app.modules.rag.vectorstore.pgvector import vectorstore
from app.config.rag import DATABASE_URL


def create_vector_store(chunks):
    """Store document chunks in PostgreSQL using PGVector"""

    print("Adding document embeddings to PostgreSQL...")

    # Add chunks to the existing vector store
    vectorstore.add_documents(chunks)

    print("--- Finished storing documents ---")

    print(f"Successfully added {len(chunks)} chunks to PostgreSQL")

    return vectorstore


def ingest_documents():
    """Main ingestion pipeline"""
    print("=== RAG Document Ingestion Pipeline ===\n")
    
    # Define paths
    docs_path = "documents"


    # Step 1: Check existing embeddings in PostgreSQL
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

    # Step 2: Skip ingestion if embeddings already exist
    if existing_count > 0:

        print("Vector store already contains embeddings.")
        print("Skipping ingestion.")

        return vectorstore

 

    # Step 3: Load documents
    # documents = load_documents(docs_path)  
    # print(f"Load {len(documents)} documents")

    # # Step 4: Split into chunks
    # chunks = split_documents(documents)
    
    documents = load_pdf("documents/attention-is-all-you-need.pdf")
    
    # # Step 5: Create vector store
    print("Vector store is empty. Adding documents...")

    # vectorstore.add_documents(chunks)
    vectorstore.add_documents(documents)

    print("\n✅ Ingestion complete! Documents added to PostgreSql vectorstore")

    return vectorstore

if __name__ == "__main__":
    ingest_documents()




