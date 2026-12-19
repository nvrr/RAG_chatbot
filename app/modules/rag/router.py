
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config.database import get_session

from app.modules.rag.schemas import RAGChatRequest, RAGChatResponse
from app.modules.rag.service import chat_with_rag
from app.modules.auth.dependencies import get_current_user

rag_router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
    responses={404: {"description": "Not found"}},
)


@rag_router.post("/chat", response_model=RAGChatResponse)
def rag_chat(
    data: RAGChatRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return chat_with_rag(
        data=data,
        session=session,
        current_user=current_user,
    )


