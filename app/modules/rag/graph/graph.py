from langgraph.graph import StateGraph, START, END

from app.modules.rag.graph.state import RAGState
from app.modules.rag.graph.nodes import (
    rewrite_question_node,
    multi_query_node,
    hybrid_retrieval_node,
    rerank_node,
    prepare_context_node,
    generate_answer_node,
    prepare_response_node,
)

from app.config.checkpointer import checkpointer


def build_rag_graph():

    builder = StateGraph(RAGState)

    # Register nodes
    builder.add_node("rewrite_question", rewrite_question_node)
    builder.add_node("multi_query", multi_query_node)
    builder.add_node("hybrid_retrieval", hybrid_retrieval_node)
    builder.add_node("rerank", rerank_node)
    builder.add_node("prepare_context", prepare_context_node)
    builder.add_node("generate_answer", generate_answer_node)
    builder.add_node("prepare_response", prepare_response_node)

    # Connect nodes
    builder.add_edge(START, "rewrite_question")
    builder.add_edge("rewrite_question", "multi_query")
    builder.add_edge("multi_query", "hybrid_retrieval")
    builder.add_edge("hybrid_retrieval", "rerank")
    builder.add_edge("rerank", "prepare_context")
    builder.add_edge("prepare_context", "generate_answer")
    builder.add_edge("generate_answer", "prepare_response")
    builder.add_edge("prepare_response", END)

    return builder.compile(checkpointer=checkpointer)


rag_graph = build_rag_graph()