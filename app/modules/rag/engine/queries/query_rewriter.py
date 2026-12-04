import logging
from typing import Dict, List

from langchain_core.prompts import ChatPromptTemplate

from app.modules.rag.engine.llm import get_llm
from app.modules.rag.prompts.query_prompts import rewrite_prompt

logger = logging.getLogger(__name__)

llm = get_llm()

def rewrite_question(question: str, recent_history: List[Dict]) -> str:
    """Rewrite a follow-up question as a standalone retrieval query."""
    if not recent_history:
        return question

    history_text = "\n".join(
        f"{message.get('role', 'unknown')}: {message.get('content', '')}"
        for message in recent_history
        if message.get("content")
    )

    if not history_text.strip():
        return question

    try:
        response = (rewrite_prompt | llm).invoke(
            {
                "chat_history": history_text,
                "question": question,
            }
        )
        rewritten_question = response.content.strip()

        if not rewritten_question:
            logger.warning("Question rewriting returned an empty response.")
            return question

        logger.info("Question rewriting completed.")
        return rewritten_question

    except Exception:
        logger.exception("Question rewriting failed; using original question.")
        return question
