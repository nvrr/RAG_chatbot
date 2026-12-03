import os
import resend


resend.api_key = os.getenv("RESEND_API_KEY")


async def send_otp_email(to_email: str, otp: str):

    params = {
        "from": os.getenv("EMAIL_FROM"),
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