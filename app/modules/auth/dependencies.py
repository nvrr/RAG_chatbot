
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.config.jwt import decode_access_token
from app.modules.auth.service import verify_user_session
from app.modules.users.models import User


auth_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme),
    db: Session = Depends(get_session),
) -> User:
    
    # 0 : Extract access token
    access_token = credentials.credentials
    # Step 1: Verify JWT
    payload = decode_access_token(access_token)

    # Step 2: Extract user ID and session ID
    user_id = payload.get("user_id")
    session_id = payload.get("session_id")

    if not user_id or not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        )

    # Step 3: Verify database session
    verify_user_session(
        session_id=session_id,
        db=db,
    )

    # Step 4: Retrieve a single  user
    user = db.scalar(
        select(User).where(
            User.id == int(user_id),
            User.is_active.is_(True),
            User.is_verified.is_(True),
        )
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or account unavailable",
        )

    return user


