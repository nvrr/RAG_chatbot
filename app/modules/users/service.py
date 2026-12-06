



from fastapi import HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from app.modules.users.models import User,Role
from app.config.security import hash_password, is_password_strong_enough
from app.modules.email.service import create_email_otp
from app.modules.email.sender import send_otp_email
from app.modules.users.schemas import UserUpdateRequest

async def create_user_account(data,session):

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
