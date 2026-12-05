from html import escape
import os
import resend

from app.config.settings import get_settings 

settings = get_settings()

EMAIL_FROM = settings.EMAIL_FROM
resend.api_key = settings.RESEND_API_KEY.get_secret_value()


async def send_otp_email(to_email: str, otp: str):

    params = {
        "from": EMAIL_FROM,
        "to": [to_email],
        "subject": "Verify your email address",
        "html": f"""
            <h2>Email Verification</h2>
            <p>Your verification code is:</p>
            <h1>{otp}</h1>
            <p>This code expires in 10 minutes.</p>
        """
    }

    return await resend.Emails.send_async(params)


    
async def send_password_reset_email(to_email: str, reset_url: str):

    # prevents unsafe HTML injection.
    safe_reset_url = escape(reset_url, quote=True)

    params = {
        "from": EMAIL_FROM,
        "to": [to_email],
        "subject": "Reset your password",
        "html": f"""
            <h2>Password Reset</h2>

            <p>We received a request to reset your password.</p>

            <p>
                <a href="{safe_reset_url}">
                    Reset Password
                </a>
            </p>

            <p>This link expires in 15 minutes.</p>

            <p>If you didn't request this, ignore this email.</p>
        """
    }

    return await resend.Emails.send_async(params)