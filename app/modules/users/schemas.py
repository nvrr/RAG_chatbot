
from typing import Union
from datetime import datetime

from pydantic import EmailStr, Field, BaseModel
from app.config.schemas import ORMBaseModel
from app.modules.roles.schemas import RoleResponse

class RegisterUserRequest(BaseModel):
    name: str = Field(
        min_length=3,
        max_length=150,
        description="User's full name"
    )
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
        description="User password"
    )


    
class UserResponse(ORMBaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool
    created_at: datetime | None = None

class UserUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)


class UserResponseWithRolesPermissions(UserResponse):
    roles: list[RoleResponse] = Field(default_factory=list)

# =[] → Pydantic handles the mutable default safely.
# Field(default_factory=list) → Explicitly creates a new list whenever a default is needed.


class AdminCreateUserRequest(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class AdminUserUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    is_active: bool | None = None
