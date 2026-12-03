
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.config.database import get_session

from app.modules.rag.schemas import ChatRequest, RAGResponse

from app.modules.rag.engine.pipeline import generate_answer

from app.modules.rag.engine.exceptions import (
    LLMServiceError,
    RetrievalError,
    AnswerGenerationError,
    RAGError,
)

rag_router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
    responses={404: {"description": "Not found"}},
)

# @user_router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
# async def register_user(data: RegisterUserRequest, session: Session = Depends(get_session)):
#     return await create_user_account(data, session)

@rag_router.post("/chat",status_code=status.HTTP_201_CREATED, response_model=RAGResponse)
def chat(request: ChatRequest,session: Session = Depends(get_session)):

    try:
        return generate_answer(request.question)

    except RetrievalError:
        raise HTTPException(
            status_code=503,
            detail="Document retrieval service is unavailable."
        )

    except LLMServiceError:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable."
        )

    except AnswerGenerationError:
        raise HTTPException(
            status_code=503,
            detail="Unable to generate an answer right now."
        )

    except RAGError:
        raise HTTPException(
            status_code=500,
            detail="An error occurred in the RAG pipeline."
        )
