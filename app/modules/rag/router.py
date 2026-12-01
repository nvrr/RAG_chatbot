
from fastapi import APIRouter, HTTPException

from app.modules.rag.schemas import ChatRequest

from app.modules.rag.engine.pipeline import generate_answer

from app.modules.rag.engine.exceptions import (
    LLMServiceError,
    RetrievalError,
    AnswerGenerationError,
    RAGError,
)


router = APIRouter(tags=["RAG"])


@router.post("/chat")
def chat(request: ChatRequest):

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
