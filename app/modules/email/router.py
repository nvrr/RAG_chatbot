from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_session
from app.modules.users.schemas import  UserResponse
from app.modules.email.schemas import VerifyEmailOTP
from app.modules.email.service import verify_email_otp
from app.modules.email.schemas import ResendEmailOTP
from app.modules.email.service import resend_email_otp
from app.modules.email.sender import send_otp_email
from app.config.responses import BaseResponse

email_router = APIRouter(
    prefix="/email",
    tags=["Email Verification"]
)


@email_router.post(
    "/verify",
    response_model=BaseResponse[UserResponse]
)
def verify_email(data: VerifyEmailOTP, session: Session = Depends(get_session)):

    user = verify_email_otp(
        session=session,
        email=data.email,
        otp=data.otp
    )

    return BaseResponse(
        success=True,
        message="Email verified successfully",
        data=user
    )


@email_router.post("/resend")
async def resend_otp(
    data: ResendEmailOTP,
    session: Session = Depends(get_session)
):
    otp = resend_email_otp(session, data.email)

    if otp:
        await send_otp_email(data.email, otp)

    return {
        "success": True,
        "message": "If the account is eligible, a verification email will be sent."
    }