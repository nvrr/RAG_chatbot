
import logging
import json
from pathlib import Path

from langchain_core.messages import HumanMessage, AIMessage

from app.modules.rag.engine.queries.query_rewriter import rewrite_question
from app.modules.rag.engine.queries.multi_query import (
    generate_multi_query_variations,
)
from app.modules.rag.engine.exceptions import LLMServiceError
from app.modules.rag.engine.retrievers.hybrid_retriever import hybrid_search
from app.modules.rag.engine.rerankers.cohere_reranker import (
    rerank_documents,
)
from app.modules.rag.engine.llm import get_llm
from app.modules.rag.prompts.answer_prompts import answer_prompt



logger = logging.getLogger(__name__)

def rewrite_question_node(state):

    question = state["question"]

    # Get the last 10 messages, excluding the current question.
    previous_messages = state["messages"][:-1][-10:]

    # Convert LangChain messages to the format expected by rewrite_question().
    recent_history = []

    for message in previous_messages:

        if isinstance(message, HumanMessage):
            role = "user"

        elif isinstance(message, AIMessage):
            role = "assistant"

        else:
            continue

        recent_history.append({
            "role": role,
            "content": message.content
        })

    # Rewrite only when previous conversation exists.
    if recent_history:
        search_question = rewrite_question(
            question,
            recent_history
        )
    else:
        search_question = question

    return {
        "search_question": search_question
    }

    
def multi_query_node(state):

    search_question = state["search_question"]

    try:
        variations = generate_multi_query_variations(
            search_question
        )

    except LLMServiceError:
        logger.warning(
            "Multi-query generation failed. Using original question."
        )
        variations = []

    search_queries = list(dict.fromkeys(
        [search_question] + variations
    ))

    return {
        "search_queries": search_queries
    }


def hybrid_retrieval_node(state):

    search_queries = state["search_queries"]

    # Search using all generated queries and combine results using RRF.
    retrieval_results = hybrid_search(search_queries)

    # hybrid_search returns (Document, score) tuples.
    retrieved_documents = [
        document
        for document, score in retrieval_results
    ]

    return {
        "retrieved_documents": retrieved_documents
    }


def rerank_node(state):

    documents = state["retrieved_documents"]
    search_question = state["search_question"]

    if not documents:
        return {
            "reranked_documents": []
        }

    try:
        reranked_documents = rerank_documents(
            documents=documents,
            query=search_question,
        )

    except Exception:
        logger.exception(
            "Cohere reranking failed. Using retrieved documents."
        )

        reranked_documents = documents[:8]

    return {
        "reranked_documents": reranked_documents
    }


def prepare_context_node(state):
    documents = state["reranked_documents"]

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    return {"context": context}


def generate_answer_node(state):
    question = state["search_question"]
    context = state["context"]

    if not context:
        answer = "I could not find relevant information."
    else:
        llm = get_llm()

        response = (answer_prompt | llm).invoke({
            "question": question,
            "context": context,
        })

        answer = response.content.strip()

    return {
        "answer": answer,
        "messages": [AIMessage(content=answer)],
    }


def prepare_response_node(state):
    logger.info("prepare_response_node EXECUTED")

    sources = {}
    images = []
    tables = []

    for document in state["reranked_documents"]:

        metadata = document.metadata

        file_name = metadata.get("file_name")
        file_type = metadata.get("file_type")
        pages = metadata.get("pages", [])

        # Group chunks belonging to the same file
        if file_name not in sources:
            sources[file_name] = {
                "file_name": file_name,
                "file_type": file_type,
                "pages": set()
            }

        sources[file_name]["pages"].update(pages)

        original_content = metadata.get("original_content", {})

        if isinstance(original_content, str):
            try:
                original_content = json.loads(original_content)
            except json.JSONDecodeError:
                original_content = {}

        if not isinstance(original_content, dict):
            original_content = {}

        # Extract tables
        for table in original_content.get("tables_html", []):
            tables.append({
                "file_name": file_name,
                "pages": pages,
                "content": table
            })

        # Extract images
        for image_base64 in original_content.get("images_base64", []):
            images.append({
                "file_name": file_name,
                "pages": pages,
                "base64": image_base64
            })

    formatted_sources = []

    for source in sources.values():
        source["pages"] = sorted(source["pages"])
        formatted_sources.append(source)

    logger.info("Prepared sources: %s", formatted_sources)
    
    return {
        "sources": formatted_sources,
        "images": images,
        "tables": tables
    }

