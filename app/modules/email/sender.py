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