from datetime import datetime, timedelta, timezone
from fastapi import HTTPException

from app.modules.email.models import EmailOTP
from app.modules.users.models import User
from app.modules.email.utils import generate_otp, hash_otp, verify_otp


def create_email_otp(session, user_id: int):

    # Generate 6-digit OTP
    otp = generate_otp()

    # Save OTP hash, never the actual OTP
    otp_record = EmailOTP(
        user_id=user_id,
        otp_hash=hash_otp(otp),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)
    )

    session.add(otp_record)
    session.commit()

    return otp


def verify_email_otp(session, email: str, otp: str):

    user = session.query(User).filter(
        User.email == email
    ).first()

    if not user:
        raise HTTPException(400, "Invalid email or OTP")

    if user.is_verified:
        raise HTTPException(400, "Email already verified")

    otp_record = session.query(EmailOTP).filter(
        EmailOTP.user_id == user.id,
        EmailOTP.consumed_at.is_(None)
    ).order_by(EmailOTP.created_at.desc()).first()

    if not otp_record:
        raise HTTPException(400, "OTP not found. Request a new OTP")

    if otp_record.attempts >= 5:
        raise HTTPException(400, "Too many attempts. Request a new OTP")

    if datetime.now(timezone.utc) >= otp_record.expires_at:
        raise HTTPException(400, "OTP expired. Request a new OTP")

    if not verify_otp(otp, otp_record.otp_hash):
        otp_record.attempts += 1
        session.commit()
        raise HTTPException(400, "Invalid email or OTP")

    # OTP is correct
    now = datetime.now(timezone.utc)

    otp_record.consumed_at = now
    user.is_verified = True
    user.is_active = True
    user.verified_at = now

    session.commit()

    return user


def resend_email_otp(session, email: str):

    user = session.query(User).filter(
        User.email == email
    ).first()

    # Don't reveal whether an email exists
    if not user or user.is_verified:
        return None

    now = datetime.now(timezone.utc)

    latest_otp = session.query(EmailOTP).filter(
        EmailOTP.user_id == user.id
    ).order_by(EmailOTP.created_at.desc()).first()

    # 60-second resend cooldown
    if latest_otp and now < latest_otp.created_at + timedelta(seconds=60):
        return None

    # Invalidate previous OTPs
    session.query(EmailOTP).filter(
        EmailOTP.user_id == user.id,
        EmailOTP.consumed_at.is_(None)
    ).update({"expires_at": now})

    session.commit()

    # Generate and save new OTP
    return create_email_otp(session, user.id)