from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.config.responses import BaseResponse
from app.modules.auth.schemas import ForgotPasswordRequest, LoginRequest, LoginResponse, RefreshTokenRequest, ResetPasswordRequest
from app.modules.auth.service import create_password_reset_token, login_user, refresh_user_tokens, refresh_user_tokens, logout_all_devices, reset_user_password
from app.config.jwt import decode_access_token
from app.modules.auth.dependencies import auth_scheme, get_current_user
from app.modules.auth.service import logout_user
from app.modules.users.models import User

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


@auth_router.post("/logout", response_model=BaseResponse[None])
def user_logout(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    payload = decode_access_token(credentials.credentials)

    logout_user(
        session_id=payload["session_id"],
        db=db,
    )

    return {
        "success": True,
        "message": "Logout successful",
        "data": None,
    }

# refresh token route
@auth_router.post(
    "/refresh",
    response_model=BaseResponse[LoginResponse],
)
def refresh_tokens(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_session),
):
    tokens = refresh_user_tokens(
        refresh_token=refresh_data.refresh_token,
        db=db,
    )

    return {
        "success": True,
        "message": "Tokens refreshed successfully",
        "data": tokens,
    }



@auth_router.post(
    "/logout-all",
    response_model=BaseResponse[None],
)
def logout_all(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    logout_all_devices(
        user_id=current_user.id,
        db=db,
    )

    return {
        "success": True,
        "message": "Logged out from all devices successfully",
        "data": None,
    }


@auth_router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_session),
):
    await create_password_reset_token(request.email, db)

    return {
        "success": True,
        "message": "If your email is registered, you will receive a password reset link.",
        "data": None,
    }



@auth_router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_session),
):
    reset_user_password(
        token=request.token,
        new_password=request.new_password,
        db=db,
    )

    return {
        "success": True,
        "message": "Password reset successfully. Please log in.",
        "data": None,
    }