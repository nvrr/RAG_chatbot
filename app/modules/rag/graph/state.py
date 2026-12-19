from typing import Annotated
from langchain_core.documents import Document
from langchain_core.messages import AnyMessage
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages


class RAGState(MessagesState):

    # Conversation history
    messages: Annotated[list[AnyMessage], add_messages]

    # Current question
    question: str

    # whether to continue retrieval or ask the user for clarification///clarification_question: str
    needs_clarification: bool

    # stores the question to show the user.
    clarification_question: str

    # Retrieval fields
    search_question: str
    search_queries: list[str]
    retrieved_documents: list[Document]
    reranked_documents: list[Document]

    context: str

    # Final response
    answer: str
    sources: list[dict]
    images: list[dict]
    tables: list[dict]



