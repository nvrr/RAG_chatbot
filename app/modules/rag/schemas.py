from pydantic import BaseModel, Field
from typing import Optional


class RAGChatRequest(BaseModel):
    thread_id: int | None = None
    question: str = Field(min_length=1)


class RAGChatResponse(BaseModel):
    thread_id: int
    answer: str
    sources: list[dict] = Field(default_factory=list)
    images: list[dict] = Field(default_factory=list)
    tables: list[dict] = Field(default_factory=list)





    
    
