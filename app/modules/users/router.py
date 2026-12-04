

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.users.schemas import  RegisterUserRequest, UserResponse
from app.modules.users.service import create_user_account
from app.config.responses import BaseResponse

user_router = APIRouter(
    prefix="/users",
    tags=["Users"],
    responses={404: {"description": "Not found"}},
)


@user_router.post("/register", status_code=status.HTTP_201_CREATED, response_model=BaseResponse[UserResponse])
async def register_user(data: RegisterUserRequest, session: Session = Depends(get_session)):
    user = await create_user_account(data, session)

    return BaseResponse(
        success=True,
        message="User registered successfully",
        data=user
    )



@user_router.get(
    "/me",
    response_model=BaseResponse[UserResponse],
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "message": "Profile retrieved successfully",
        "data": current_user,
    }