import logging
import time
from typing import List

from app.modules.rag.engine.llm import get_llm
from app.modules.rag.engine.exceptions import LLMServiceError
from app.modules.rag.engine.queries.models import QueryVariations
from app.modules.rag.prompts.query_prompts import multi_query_prompt

logger = logging.getLogger(__name__)


llm = get_llm()


start = time.perf_counter()

def generate_multi_query_variations(original_query: str) -> List[str]:
    """Generate up to three alternative retrieval queries."""
    try:
        print("Creating structured LLM output...", flush=True)
        structured_llm = llm.with_structured_output(QueryVariations)

        prompt = multi_query_prompt.invoke({
            "original_query": original_query
        })

        print("Invoking multi-query LLM...", flush=True)
        response = structured_llm.invoke(prompt)

        print(
    f"Multi-query generation took "
    f"{time.perf_counter() - start:.2f} seconds",
    flush=True
)
        
        variations = [
            query.strip()
            for query in response.queries
            if query and query.strip()
        ]

        # Remove duplicate variations while preserving order.
        variations = list(dict.fromkeys(variations))
        print(f"multi queries: {variations}")
        return variations

    except Exception as exc:
        logger.exception("Multi-query generation failed.")
        raise LLMServiceError(
            "Failed to generate query variations"
        ) from exc
