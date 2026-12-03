
from typing import Union, Generic, TypeVar
from datetime import datetime

from pydantic import EmailStr, Field, BaseModel, ConfigDict


T = TypeVar("T")

class UserBaseResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
    success: bool
    message: str
    data: T | None = None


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
    created_at: Union[str, None, datetime] = None



# used in another location
# from typing import Generic, TypeVar

# from pydantic import BaseModel, ConfigDict

# T = TypeVar("T")

# class BaseResponse(BaseModel, Generic[T]):
#     model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
#     success: bool
#     message: str
#     data: T | None = None

#     @router.get("/{user_id}", response_model=BaseResponse[UserResponse])
# def get_user(user_id: int, db: Session = Depends(get_session)):

#     user = db.query(User).filter(User.id == user_id).first()

#     return BaseResponse(
#         success=True,
#         message="User fetched successfully",
#         data=user
#     )