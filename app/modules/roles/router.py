from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.config.responses import BaseResponse
from app.modules.roles.schemas import RoleResponse
from app.modules.roles.service import get_all_roles
from app.modules.roles.dependencies import require_permission
from app.modules.users.models import User

role_router = APIRouter(
    prefix="/roles",
    tags=["Roles"],
)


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