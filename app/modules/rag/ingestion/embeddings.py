from langchain_huggingface import HuggingFaceEmbeddings

from app.config.rag import EMBEDDING_MODEL

embedddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,

    model_kwargs={
        "device": "cpu"
    },


    encode_kwargs={
        "normalize_embeddings" : True
    }
)

