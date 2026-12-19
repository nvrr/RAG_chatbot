from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class QueryVariations(BaseModel):
    queries: List[str] = Field(min_length=1, max_length=3)
