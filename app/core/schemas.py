
from typing import Generic, TypeVar
from pydantic import BaseModel, ConfigDict



T = TypeVar("T")


class OffsetPaginationResponse(BaseModel, Generic[T]):
    data: list[T]
    next: str | None = None
    prev: str | None = None


from pydantic import BaseModel, Field


class OffsetPaginationRequest(BaseModel):
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=20, ge=1, le=100)

    