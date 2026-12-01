from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class RewriteDecision(BaseModel):
    action: Literal["ready", "clarify"]
    rewritten_question: Optional[str] = Field(
        default=None,
        description="A complete question ready for retrieval",
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="A question asking the user for missing information",
    )


class QueryVariations(BaseModel):
    queries: List[str] = Field(min_length=1, max_length=3)
