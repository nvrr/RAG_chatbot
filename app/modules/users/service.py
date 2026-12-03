



from fastapi import HTTPException

from app.modules.users.models import User
from app.config.security import hash_password, is_password_strong_enough
from app.modules.email.service import create_email_otp
from app.modules.email.sender import send_otp_email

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

    session.add(user)
    session.commit()
    session.refresh(user)

    # Generate and send OTP
    otp = create_email_otp(session, user.id)

    # Send OTP ro users email
    await send_otp_email(user.email, otp)

    return user