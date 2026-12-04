import os
import secrets
import hashlib
import hmac

from app.config.settings import get_settings

settings = get_settings()


OTP_SECRET = settings.OTP_SECRET.get_secret_value()

if not OTP_SECRET:
    raise RuntimeError("OTP_SECRET is missing from environment variables")


def generate_otp():
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str):
    return hmac.new(
        OTP_SECRET.encode(),
        otp.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_otp(otp: str, stored_hash: str):
    return hmac.compare_digest(
        hash_otp(otp),
        stored_hash
    )