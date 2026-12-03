from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    question: str



class RAGSourceResponse(BaseModel):
    source: str
    file_name: str
    file_type: str

    original_content: Optional[str] = None

    chunk_id: Optional[str] = None
    keyword_score: Optional[float] = None
    relevance_score: Optional[float] = None


class RAGResponse(BaseModel):
    answer: str
    sources: list[RAGSourceResponse]