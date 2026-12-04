
from typing import Union
from datetime import datetime

from pydantic import EmailStr, Field, BaseModel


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


    
class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool
    created_at: datetime | None = None

class UserUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)