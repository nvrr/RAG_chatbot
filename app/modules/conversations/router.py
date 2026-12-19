
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.conversations.schemas import (
    ChatThreadCreateResponse,
    ChatThreadResponse,
)
from app.modules.conversations.service import (
    create_conversation,
    get_conversations,
    get_conversation,
    delete_conversation,
)


conversations_router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@conversations_router.post(
    "",
    response_model=ChatThreadCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return create_conversation(session, current_user)


@conversations_router.get(
    "",
    response_model=list[ChatThreadResponse],
)
def get_conversations_endpoint(
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return get_conversations(session, current_user)


@conversations_router.get(
    "/{thread_id}",
    response_model=ChatThreadResponse,
)
def get_conversation_endpoint(
    thread_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return get_conversation(thread_id, session, current_user)


@conversations_router.delete(
    "/{thread_id}",
    status_code=status.HTTP_200_OK,
)
def delete_conversation_endpoint(
    thread_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    return delete_conversation(thread_id, session, current_user)




