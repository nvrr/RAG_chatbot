from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from fastapi import HTTPException, status

from app.modules.users.models import Role, Permission

# ===== GET ALl Roles
def get_all_roles(db: Session):
    return db.scalars(
        select(Role)
        .options(
            selectinload(Role.permissions)
        )
        .order_by(Role.id)
    ).all()



# ===================Role–Permission Management=====

def get_all_permissions(db: Session):
    return db.scalars(
        select(Permission).order_by(Permission.id)
    ).all()


def assign_permission_to_role(
    role_id: int,
    permission_id: int,
    db: Session,
):
    role = db.get(Role, role_id)

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    permission = db.get(Permission, permission_id)

    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )

    if permission in role.permissions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Permission already assigned to this role",
        )

    role.permissions.append(permission)

    db.commit()
    db.refresh(role)

    return role


def remove_permission_from_role(
    role_id: int,
    permission_id: int,
    db: Session,
):
    role = db.get(Role, role_id)

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    permission = db.get(Permission, permission_id)

    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )

    if permission not in role.permissions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Permission is not assigned to this role",
        )

    role.permissions.remove(permission)

    db.commit()
    db.refresh(role)

    return role

# ===========Role–Permission Management--end----
