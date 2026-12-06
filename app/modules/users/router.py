

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.users.schemas import  RegisterUserRequest, UserResponse, UserResponseWithRolesPermissions, UserUpdateRequest
from app.modules.users.service import create_user_account, delete_my_account_service, get_user_by_id, get_user_with_roles_permissions, update_user_profile
from app.config.responses import BaseResponse
from app.modules.roles.dependencies import require_permission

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
    response_model=BaseResponse[UserResponseWithRolesPermissions],
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    user = get_user_with_roles_permissions(current_user.id, db)

    return {
        "success": True,
        "message": "Profile retrieved successfully",
        "data": user,
    }



@user_router.get(
    "/{user_id}",
    response_model=BaseResponse[UserResponseWithRolesPermissions],
)
def get_user_details(
    user_id: int,
    db: Session = Depends(get_session),
    current_user: User = Depends(require_permission("users.read")),
):
    # user = get_user_by_id(user_id, db)
    user = get_user_with_roles_permissions(user_id, db)

    return {
        "success": True,
        "message": "User details retrieved successfully",
        "data": user,
    }



@user_router.put(
    "/me",
    response_model=BaseResponse[UserResponse],
)
def update_my_profile(
    update_data: UserUpdateRequest,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    updated_user = update_user_profile(
        current_user=current_user,
        update_data=update_data,
        db=db,
    )

    return {
        "success": True,
        "message": "Profile updated successfully",
        "data": updated_user,
    }


@user_router.delete(
    "/me",
    response_model=BaseResponse[None],
)
def delete_my_account(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    delete_my_account_service(
        current_user=current_user,
        db=db,
    )

    return {
        "success": True,
        "message": "Account deleted successfully",
        "data": None,
    }