
from fastapi import APIRouter

from app.modules.rag.router import router as rag_router


api_router = APIRouter()

api_router.include_router(rag_router)
