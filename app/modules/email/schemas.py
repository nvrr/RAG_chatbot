from pydantic import BaseModel, EmailStr, Field


class VerifyEmailOTP(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")

class ResendEmailOTP(BaseModel):
    email: EmailStr

    