from fastapi import Depends, HTTPException, status
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import Permission, Role, User


def require_permission(permission_name: str):

# FastAPI needs a dependency function that it can execute when an API request arrives.
    def permission_checker(
        current_user=Depends(get_current_user),
        db: Session = Depends(get_session),
    ):

        has_permission = db.scalar(
            select(
                exists().where(
                    User.id == current_user.id,
                    User.roles.any(
                        Role.permissions.any(
                            Permission.name == permission_name
                        )
                    ),
                )
            )
        )

        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to perform this action",
            )

        return current_user

    return permission_checker

    