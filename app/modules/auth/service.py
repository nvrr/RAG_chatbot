

from datetime import datetime, timedelta, timezone
import secrets
from sqlalchemy import func, select, update, delete
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.modules.auth.models import PasswordResetToken
from app.modules.users.models import User, UserToken
from app.config.security import hash_password, is_password_strong_enough, verify_password
from app.config.settings import get_settings
from app.config.jwt import (
    generate_session_id,
    create_access_token,
    generate_refresh_token,
    decode_refresh_token
)
from app.config.security import hash_token,generate_password_reset_token
from app.modules.email.sender import send_password_reset_email


settings = get_settings()
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

def login_user(email: str, password: str, db: Session) -> dict:

    # Step 1: Verify user credentials
    user = authenticate_user(
        email=email,
        password=password,
        db=db,
    )

    # Step 2: Generate tokens and save login session
    tokens = create_user_session(
        user=user,
        db=db,
    )

    return {
    "success": True,
    "message": "Login successful",
    "data": tokens,  }

def authenticate_user(email: str, password: str, db: Session) -> User:

    # 1. Find user by email
    user = db.scalar(
        select(User).where(User.email == email)
    )

    # 2. Check user exists and password matches
    if not user or not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # 3. Check account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is disabled"
        )

    # 4. Check email is verified
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email first"
        )

    return user

# Generate access and refresh JWTs
def create_user_session(user: User, db: Session) -> dict:

    current_time = datetime.now(timezone.utc)

    # 1. Generate a unique session ID
    session_id = generate_session_id()

    # 2. Generate access and refresh JWTs
    access_token = create_access_token(
        user_id=user.id,
        session_id=session_id,
    )

    refresh_token = generate_refresh_token(
        user_id=user.id,
        session_id=session_id,
    )

    # 3. Calculate refresh session expiry
    session_expiry = current_time + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )

    # 4. Create database session record
    user_token = UserToken(
        user_id=user.id,
        access_key_hash=hash_token(session_id),
        refresh_token_hash=hash_token(refresh_token),
        expires_at=session_expiry,
    )

    # 5. Save session in PostgreSQL
    try:
        db.add(user_token)
        db.commit()
    except Exception:
        db.rollback()
        raise

    # 6. Return tokens to frontend
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


#=====================================


#1. check whether the login session is still active in PostgreSQL.
#2.  Why? A JWT can be valid but its session may have been revoked 
#         because the user logged out.

def verify_user_session(
    session_id: str,
    db: Session,
) -> UserToken:

    session_hash = hash_token(session_id)

    user_token = db.scalar(
        select(UserToken).where(
            UserToken.access_key_hash == session_hash,
            UserToken.revoked_at.is_(None),
            UserToken.expires_at > datetime.now(timezone.utc),
        )
    )

    if not user_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_token

# ===============================================================

def logout_user(session_id: str, db: Session) -> None:
    session_hash = hash_token(session_id)

    user_token = db.scalar(
        select(UserToken).where(
            UserToken.access_key_hash == session_hash,
            UserToken.revoked_at.is_(None),
        )
    )

    if user_token:
        user_token.revoked_at = datetime.now(timezone.utc)
        db.commit()

# =================================================================
def refresh_user_tokens(refresh_token: str, db: Session) -> dict:

    # 1. Decode and validate refresh token
    payload = decode_refresh_token(refresh_token)

    user_id = payload.get("user_id")
    session_id = payload.get("session_id")

    if not user_id or not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # 2. Find the existing session
    user_token = db.scalar(
        select(UserToken).where(
            UserToken.user_id == int(user_id),
            UserToken.access_key_hash == hash_token(session_id),
            UserToken.refresh_token_hash == hash_token(refresh_token),
            UserToken.revoked_at.is_(None),
            UserToken.expires_at > datetime.now(timezone.utc),
        )
    )

    if not user_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired, revoked, or already used",
        )

    # 3. Generate new tokens for the same session
    new_access_token = create_access_token(user_id, session_id)
    new_refresh_token = generate_refresh_token(user_id, session_id)

    # 4. Replace the old refresh-token hash
    user_token.refresh_token_hash = hash_token(new_refresh_token)
    user_token.expires_at = datetime.now(timezone.utc) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )

    db.commit()

    # 5. Return new tokens
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }

# =======================================================================

def logout_all_devices(user_id: int, db: Session) -> None:

    db.execute(
        update(UserToken)
        .where(
            UserToken.user_id == user_id,
            UserToken.revoked_at.is_(None),
        )
        .values(revoked_at=func.now())
    )

    db.commit()

# =====================================================================
async def create_password_reset_token(email: str, db: Session):
    user = db.scalar(
        select(User).where(
            User.email == email,
            User.is_active.is_(True),
            User.is_verified.is_(True),
        )
    )

    if not user:
        return None

    # Generate a secure random token
    reset_token = generate_password_reset_token()

    # Store only its hash
    token_hash = hash_token(reset_token)

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
    )

    try:
        # Invalidate previous unused reset tokens
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update(
            {"used_at": datetime.now(timezone.utc)}
        )

        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        db.add(reset_record)
        db.commit()

        # Build the frontend reset link
        reset_url = (
            f"{settings.FRONTEND_URL.rstrip('/')}"
            f"/reset-password?token={reset_token}"
        )

        await send_password_reset_email(user.email, reset_url)

        return None

    except Exception:
        db.rollback()
        raise

def reset_user_password(
    token: str,
    new_password: str,
    db: Session,
):
    try:
        now = datetime.now(timezone.utc)

        # 1. Validate password strength
        if not is_password_strong_enough(new_password):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Password must contain at least 8 characters, "
                    "uppercase, lowercase, number and special character"
                ),
            )

        # 2. Hash the reset token
        token_hash = hash_token(token)

        # 3. Atomically validate and consume the reset token
        result = db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.expires_at > now,
            )
            .values(used_at=now)
            .returning(PasswordResetToken.user_id)
        )

        user_id = result.scalar_one_or_none()

        if user_id is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset link",
            )

        # 4. Find the user
        user = db.get(User, user_id)

        if not user:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset link",
            )

        # 5. Update password
        user.password = hash_password(new_password)

        # 6. Revoke all existing login sessions
        db.execute(
            update(UserToken)
            .where(
                UserToken.user_id == user.id,
                UserToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

        # 7. Save everything in one transaction
        db.commit()

        return True

    except Exception:
        db.rollback()
        raise
    





# ================================================================

# cleanup usertokens if expired, after logout all devices api, we got revoke_at:date,but expiry stills..
#  For production: Use a cloud scheduler or Cron to run the cleanup script once daily.

def cleanup_expired_sessions(db: Session) -> int:

    result = db.execute(
        delete(UserToken).where(
            UserToken.expires_at <= func.now()
        )
    )

    db.commit()

    return result.rowcount

# =================================================================





