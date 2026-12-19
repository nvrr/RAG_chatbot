
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.conversations.models import ChatThread


def create_conversation(session: Session, current_user):
    thread = ChatThread(
        user_id=current_user.id,
        title="New conversation",
    )

    session.add(thread)
    session.commit()
    session.refresh(thread)

    return thread


def get_conversations(session: Session, current_user):
    statement = (
        select(ChatThread)
        .where(ChatThread.user_id == current_user.id)
        .order_by(ChatThread.updated_at.desc())
    )

    return session.scalars(statement).all()


def get_conversation(
    thread_id: int,
    session: Session,
    current_user,
):
    statement = select(ChatThread).where(
        ChatThread.id == thread_id,
        ChatThread.user_id == current_user.id,
    )

    thread = session.scalar(statement)

    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return thread


def delete_conversation(
    thread_id: int,
    session: Session,
    current_user,
):
    thread = get_conversation(thread_id, session, current_user)

    session.delete(thread)
    session.commit()

    return {"message": "Conversation deleted successfully"}


