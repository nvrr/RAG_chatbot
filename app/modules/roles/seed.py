from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models import Role, Permission


DEFAULT_ROLES = [
    "admin",
    "customer",
    
]

DEFAULT_PERMISSIONS = [
    "products.read",
    "products.create",
    "products.update",
    "products.delete",
    "orders.read",
    "orders.create",
    "orders.update",
    "orders.delete",
    "users.read",
    "users.create",
    "users.update",
    "users.delete",
    "users.roles.update",
    "roles.permissions.update",
    "wishlist.create",
    "wishlist.read",
    "wishlist.delete",
    "cart.create",
    "cart.read",
    "cart.update",
    "cart.delete"


]

ROLE_PERMISSION_MAP = {
    "admin": DEFAULT_PERMISSIONS,
    "customer": [
        "products.read",
        "orders.read",
        "orders.create",
        "wishlist.create",
            "wishlist.read",
            "wishlist.delete",
            "cart.create",
                "cart.read",
                "cart.update",
                "cart.delete"
    ],
 
}


def seed_roles_and_permissions(db: Session):

    try:
        # 1. Create missing roles
        for role_name in DEFAULT_ROLES:
            existing_role = db.scalar(
                select(Role).where(Role.name == role_name)
            )

            if not existing_role:
                db.add(Role(name=role_name))

        # 2. Create missing permissions
        for permission_name in DEFAULT_PERMISSIONS:
            existing_permission = db.scalar(
                select(Permission).where(
                    Permission.name == permission_name
                )
            )

            if not existing_permission:
                db.add(Permission(name=permission_name))

        # Make newly added records available for querying
        # db.flush() sends pending INSERT/UPDATE/DELETE statements to PostgreSQL without committing the transaction.
        db.flush()

        # 3. Assign permissions to roles
        for role_name, permission_names in ROLE_PERMISSION_MAP.items():

            role = db.scalar(
                select(Role).where(Role.name == role_name)
            )

            for permission_name in permission_names:

                permission = db.scalar(
                    select(Permission).where(
                        Permission.name == permission_name
                    )
                )

                if permission not in role.permissions:
                    role.permissions.append(permission)

        db.commit()

    except Exception:
        db.rollback()
        raise









    