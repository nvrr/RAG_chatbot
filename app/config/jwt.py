
import secrets
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from jwt.exceptions import InvalidTokenError

from app.config.settings import get_settings

settings = get_settings()
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
JWT_SECRET_KEY= settings.JWT_SECRET_KEY.get_secret_value()
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS
JWT_ALGORITHM = settings.JWT_ALGORITHM


def generate_session_id() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(user_id: int, session_id: str) -> str:

    now = datetime.now(timezone.utc)

    payload = {
    "user_id": str(user_id),
    "session_id": session_id,
    "token_type": "access",
    "iat": int(now.timestamp()),#issued-at
    "exp": int(
            (now + timedelta(
                minutes= ACCESS_TOKEN_EXPIRE_MINUTES
            )).timestamp()
        ),
}

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )



# payload = {
#         "sub": str(user_id),
#         "sid": session_id,
#         "type": "access",
#         "iat": now,
#         "exp": now + timedelta(
#             minutes=ACCESS_TOKEN_EXPIRE_MINUTES
#         ),



def generate_refresh_token(user_id: int, session_id: str) -> str:

    current_time = datetime.now(timezone.utc)

    payload = {
        "user_id": str(user_id),
        "session_id": session_id,
        "token_type": "refresh",
        "iat": int(current_time.timestamp()),#issued-at
        "exp": int((current_time + timedelta(
                        days=REFRESH_TOKEN_EXPIRE_DAYS
                    )).timestamp()
                ),
        # "iat": current_time,
        # "exp": current_time + timedelta(
        #     days=REFRESH_TOKEN_EXPIRE_DAYS
        # ),
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

# now = datetime.now(timezone.utc)

# print(now)
# # 2026-12-04 09:53:00+00:00

#It converts a Python datetime into a Unix timestamp (number).
# print(now.timestamp())
# # 1796377980.0


# ===========================================================

def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        if payload.get("token_type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        # print(f"Decoded access token payload: {payload}")

        return payload

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# ==============================================================

def decode_refresh_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        if payload.get("token_type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        print(f"Decoded refresh token payload: {payload}")
        return payload

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

