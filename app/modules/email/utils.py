import os
import secrets
import hashlib
import hmac


OTP_SECRET = os.getenv("OTP_SECRET")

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