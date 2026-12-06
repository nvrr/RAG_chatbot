from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.config.responses import BaseResponse
from app.modules.roles.schemas import PermissionResponse, RoleResponse
from app.modules.roles.service import assign_permission_to_role, get_all_permissions, get_all_roles, remove_permission_from_role
from app.modules.roles.dependencies import require_permission
from app.modules.users.models import User

role_router = APIRouter(
    prefix="/roles",
    tags=["Roles"],
)

# GetAll Roles
@role_router.get(
    "",
    response_model=BaseResponse[list[RoleResponse]],
)
def get_roles(
    db: Session = Depends(get_session),
    current_user: User = Depends(
        require_permission("users.read")
    ),
):
    roles = get_all_roles(db)

    return {
        "success": True,
        "message": "Roles retrieved successfully",
        "data": roles,
    }

# ============Role–Permission Management
@role_router.get(
    "/permissions",
    response_model=BaseResponse[list[PermissionResponse]],
)
def get_permissions(
    db: Session = Depends(get_session),
    current_user: User = Depends(
        require_permission("roles.permissions.update")
    ),
):
    permissions = get_all_permissions(db)

    return {
        "success": True,
        "message": "Permissions retrieved successfully",
        "data": permissions,
    }

@role_router.post(
    "/{role_id}/permissions/{permission_id}",
    response_model=BaseResponse[RoleResponse],
)
def assign_permission(
    role_id: int,
    permission_id: int,
    db: Session = Depends(get_session),
    current_user: User = Depends(
        require_permission("roles.permissions.update")
    ),
):
    role = assign_permission_to_role(role_id, permission_id, db)

    return {
        "success": True,
        "message": "Permission assigned successfully",
        "data": role,
    }


@role_router.delete(
    "/{role_id}/permissions/{permission_id}",
    response_model=BaseResponse[RoleResponse],
)
def remove_permission(
    role_id: int,
    permission_id: int,
    db: Session = Depends(get_session),
    current_user: User = Depends(
        require_permission("roles.permissions.update")
    ),
):
    role = remove_permission_from_role(role_id, permission_id, db)

    return {
        "success": True,
        "message": "Permission removed successfully",
        "data": role,
    }


# ======================Role–Permission Management===END==





