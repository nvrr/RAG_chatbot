from langchain_core.messages import HumanMessage

from app.modules.conversations.models import ChatThread
from app.modules.rag.graph.graph import rag_graph
from app.modules.conversations.service import get_conversation


def chat_with_rag(data, session, current_user):

    # Create a new conversation for the first message.
    if data.thread_id is None:

        thread = ChatThread(
            user_id=current_user.id,
            title=data.question[:100]
        )

        session.add(thread)
        session.commit()
        session.refresh(thread)

    else:
        # Continue an existing conversation.
        thread = get_conversation(
            thread_id=data.thread_id,
            session=session,
            current_user=current_user,
        )

    result = rag_graph.invoke(
        {
            "question": data.question,
            "messages": [
                HumanMessage(content=data.question)
            ],
        },
        config={
            "configurable": {
                "thread_id": str(thread.id)
            }
        },
    )

    return {
        "thread_id": thread.id,
        "answer": result["answer"],
        "sources": result.get("sources", []),
        "images": result.get("images", []),
        "tables": result.get("tables", []),
    }