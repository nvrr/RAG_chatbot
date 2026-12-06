from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.users.models import Role


def get_all_roles(db: Session):
    return db.scalars(
        select(Role)
        .options(
            selectinload(Role.permissions)
        )
        .order_by(Role.id)
    ).all()