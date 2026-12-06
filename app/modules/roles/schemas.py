from pydantic import BaseModel, ConfigDict, Field
from app.config.schemas import ORMBaseModel

class PermissionResponse(ORMBaseModel):
    id: int
    name: str


class RoleResponse(ORMBaseModel):
    id: int
    name: str
    permissions: list[PermissionResponse] = Field(default_factory=list)