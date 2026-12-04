from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.config.responses import BaseResponse
from app.modules.auth.schemas import LoginRequest, LoginResponse
from app.modules.auth.service import login_user


auth_router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@auth_router.post(
    "/login",
    response_model=BaseResponse[LoginResponse],
    status_code=status.HTTP_200_OK,
)
def user_login(
    login_data: LoginRequest,
    db: Session = Depends(get_session),
):
    return login_user(
        email=login_data.email,
        password=login_data.password,
        db=db,
    )