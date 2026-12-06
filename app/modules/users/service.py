



from fastapi import HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func, select

from app.modules.users.models import User,Role
from app.config.security import hash_password, is_password_strong_enough
from app.modules.email.service import create_email_otp
from app.modules.email.sender import send_otp_email
from app.modules.users.schemas import AdminCreateUserRequest, AdminUserUpdateRequest, RegisterUserRequest, UserUpdateRequest

async def create_user_account(data: RegisterUserRequest,
    session: Session,):

    user_exist = session.query(User).filter(User.email == data.email).first()

    if user_exist:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    if not is_password_strong_enough(data.password):
        raise HTTPException(status_code=400, detail="Please provide a strong password with at least 8 characters, including uppercase, lowercase, numbers, and special characters.")


    user = User()
    user.name = data.name
    user.email = data.email 
    user.password = hash_password(data.password)  
    user.is_active = False
    user.is_verified = False

#************For RBAC
# role permission mapping
    customer_role = session.scalar(
    select(Role).where(Role.name == "customer")
       ) #Role(id=1, name="customer")

    if not customer_role:
        raise HTTPException(
            status_code=500,
            detail="Default customer role is not configured",
            )

    user.roles.append(customer_role)
    # ******** For RoleBAseAccessControl

    session.add(user)
    session.commit()
    session.refresh(user)

    # Generate and send OTP
    otp = create_email_otp(session, user.id)

    # Send OTP ro users email
    await send_otp_email(user.email, otp)

    return user


def get_user_by_id(user_id: int, db: Session) -> User:
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


def update_user_profile(
    current_user: User,
    update_data: UserUpdateRequest,
    db: Session,
) -> User:

    current_user.name = update_data.name

    db.commit()
    db.refresh(current_user)

    return current_user


def delete_my_account_service(
    current_user: User,
    db: Session,
) -> None:

    db.delete(current_user)
    db.commit()


def get_user_with_roles_permissions(user_id: int, db: Session):
    user = db.scalar(
        select(User)
        .options(
            selectinload(User.roles)
            .selectinload(Role.permissions)
        )
        .where(User.id == user_id)
    )


    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


# ==========================================================
# =======Admin controll=========

def admin_create_user(data: AdminCreateUserRequest, db: Session):
    # Check whether email already exists
    existing_user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Validate password strength
    if not is_password_strong_enough(data.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password does not meet security requirements",
        )

    # Get default customer role
    customer_role = db.scalar(
        select(Role).where(Role.name == "customer")
    )

    if not customer_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Customer role is not configured",
        )

    user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
        is_active=True,
        is_verified=True,
        verified_at=func.now(),
    )

    user.roles.append(customer_role)

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def admin_update_user(
    user_id: int,
    update_data: AdminUserUpdateRequest,
    db: Session,
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

# model_dump(exclude_unset=True)
# This converts your Pydantic request model into a Python dictionary.
# Why exclude_unset=True?
# Because the admin only sent name.
# Without exclude_unset=True, the result would be:
# {
#     "name": "John Updated",
#     "is_active": None
# }
# We don't want to accidentally overwrite fields the admin didn't provide


    update_fields = update_data.model_dump(exclude_unset=True)

    # Prevent deactivating the last active admin
    # update_fields contains only the fields the admin actually sent.
    # Case 1: Admin updates only the name  update_fields = {"name": "John"}
    # update_fields.get("is_active") returns None.
    # So, no need to check whether this is the last active admin.
    # Case 2: Admin deactivates the user
    # update_fields = {"is_active": False}
    # The condition is True, so we check whether this user is the last active admin before deactivating them.

    if update_fields.get("is_active") is False:
        ensure_not_last_active_admin(user, db)

    for field, value in update_fields.items():
        if value is not None:
            setattr(user, field, value) #setattr() is a built-in Python function that dynamically updates an object's attribute.setattr(user, "name", "John Updated") ===user.name = "John Updated"

    db.commit()
    db.refresh(user)

    return user


def admin_delete_user(user_id: int, db: Session):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    # if admin is last admin, dont delete
    ensure_not_last_active_admin(user, db)    

    db.delete(user)
    db.commit()



#    ===============Admin Assign new Role to user=================================
def assign_role_to_user(
    user_id: int,
    role_id: int,
    db: Session,
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    role = db.get(Role, role_id)

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    if role in user.roles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already has this role",
        )

    user.roles.append(role)

    db.commit()
    db.refresh(user)

    return user


def remove_role_from_user(
    user_id: int,
    role_id: int,
    db: Session,
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    role = db.get(Role, role_id)

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    if role not in user.roles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User does not have this role",
        )

   # Prevent removing the last active admin
    if role.name == "admin":
        ensure_not_last_active_admin(user, db)
   
    user.roles.remove(role)

    db.commit()
    db.refresh(user)

    return user

# =================================================
# reusable helper
def ensure_not_last_active_admin(user: User, db: Session):

    # Only check users who are active admins
    if not user.is_active:
        return

    is_admin = any(role.name == "admin" for role in user.roles)

    if not is_admin:
        return

    # Lock the admin role row //this protects against concurrent requests
    db.scalar(
        select(Role)
        .where(Role.name == "admin")
        .with_for_update()
    )

    # Count the 'active admins after acquiring the lock
    admin_count = db.scalar(
        select(func.count(User.id))
        .join(User.roles)
        .where(
            Role.name == "admin",
            User.is_active.is_(True),
        )
    )


    if admin_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove or deactivate the last active admin",
        )












