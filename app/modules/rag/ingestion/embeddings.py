from langchain_huggingface import HuggingFaceEmbeddings
from functools import lru_cache
from app.config.settings import get_settings

settings = get_settings() 

EMBEDDING_MODEL = settings.EMBEDDING_MODEL

@lru_cache(maxsize=1)
def get_embeddings():
    return HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,

    model_kwargs={
        "device": "cpu"
    },


    encode_kwargs={
        "normalize_embeddings" : True
    }
)


def warmup_embeddings():
    embeddings = get_embeddings()
    embeddings.embed_query("Initialize embedding model")