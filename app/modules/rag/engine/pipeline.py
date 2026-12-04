
import time
import logging

from typing import List

from app.modules.rag.engine.llm import llm

from app.modules.rag.engine.exceptions import (
    LLMServiceError,
    RetrievalError,
    AnswerGenerationError,
)

from app.modules.rag.engine.queries.query_rewriter import (
    rewrite_question,
)

from app.modules.rag.engine.queries.multi_query import (
    generate_multi_query_variations,
)

from app.modules.rag.engine.retrievers.hybrid_retriever import hybrid_search

from app.modules.rag.engine.rerankers.cohere_reranker import rerank_documents

from app.modules.rag.prompts.answer_prompts import answer_prompt

from app.modules.rag.engine.chat_history import (
    chat_history,
    save_chat_history,
    get_recent_history,
)

logger = logging.getLogger(__name__)



# --------------------------------
# Generate answer with chat history
# --------------------------------

def generate_answer(question: str):

    start = time.perf_counter()

    def log(message):
        elapsed = time.perf_counter() - start
        print(f"[{elapsed:.2f}s] {message}", flush=True)

    log("Starting generate_answer")

    # --------------------------------
    # 1. Prepare conversation history
    # --------------------------------

    recent_history = recent_history = get_recent_history(limit=10)

    # --------------------------------
    # 2. Rewrite question
    # --------------------------------

    print("Rewrite QUESTION:")
    print("======================================")

    if chat_history:

        log("Starting question rewriting")

        search_question = rewrite_question(
            question,
            recent_history
        )

        log("Question rewriting completed")

    else:
        search_question = question

    print(
        f"Original question: {question} "
        f"\n SEARCH Question:: {search_question}"
    )

    # --------------------------------
    # 3. Generate Multiple Query Variations
    # --------------------------------

    log("Starting multi-query generation")

    try:
        multi_query_variations = generate_multi_query_variations(
            search_question
        )

    except LLMServiceError:

        logger.warning(
            "Falling back to original question"
        )

        multi_query_variations = []

    # queries_to_search

    queries_to_search = list(dict.fromkeys(
        [search_question] + multi_query_variations
    ))

    log(f"Generated {len(queries_to_search)} search queries")

    # --------------------------------
    # 4. Hybrid retrieval + global RRF
    # --------------------------------

    reciprocal_rank_fusion_results = hybrid_search(
        queries_to_search
    )

    if not reciprocal_rank_fusion_results:

        answer = "I could not find relevant information."

        save_chat_history(
         question=question,
         standalone_question=search_question,
         answer=answer,
            )

        return {
            "answer": answer,
            "sources": []
        }

    # --------------------------------
    # 5. Apply Cohere Reranking
    # --------------------------------

    try:

        # RRF returns (Document, score) tuples.
        # Cohere expects a list of Document objects.

        rrf_documents = [
            document
            for document, score in reciprocal_rank_fusion_results
        ]

        print(
            f"Reranker starting with {len(rrf_documents)} RRF documents"
        )

        reranked_docs = rerank_documents(
            documents=rrf_documents,
            query=search_question
        )

    except Exception as exc:

        logger.exception(
            "Cohere reranking failed. Falling back to RRF results."
        )

        reranked_docs = rrf_documents[:8]

        raise RetrievalError(
            "Failed to rerank retrieved documents"
        ) from exc

    print("reranker completed")

    top_chunks = reranked_docs

    if not top_chunks:

        answer = "I could not find relevant information."

        save_chat_history(
            question=question,
            answer=answer,
            )

        return {
            "answer": answer,
            "sources": []
        }

    # --------------------------------
    # 6. Prepare context
    # --------------------------------

    context = "\n\n".join(
        document.page_content
        for document in top_chunks
    )

    log("Context prepared")

    print(
        f"documents sending to llm are: {len(top_chunks)}"
    )

    # --------------------------------
    # 7. Generate answer
    # --------------------------------

    log("Starting answer generation")

    try:

        answer_chain = answer_prompt | llm

        response = answer_chain.invoke({
            "context": context,
            "question": search_question
        })

        answer = response.content

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("LLM returned an empty answer")

        log("Answer generation completed")

    except Exception as exc:

        logger.exception("Answer generation failed")

        raise AnswerGenerationError(
            "Failed to generate the final answer"
        ) from exc

    # --------------------------------
    # 8. Save conversation history
    # --------------------------------

    save_chat_history(
            question=question,
            standalone_question=search_question,
            answer=answer,
               )

    # --------------------------------
    # 9. Return response
    # --------------------------------

    return {
        "answer": answer,
        "sources": [
            document.metadata
            for document in top_chunks
        ],
    }













if __name__ == "__main__":
    generate_answer()