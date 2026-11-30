"""The account emails: verification and password reset. Sent through app.services.email."""
from app.config import settings
from app.core.security import PASSWORD_RESET_EXPIRE_MINUTES
from app.services.email import send_email


def _link(path: str, token: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}{path}?token={token}"


async def send_verification_email(to_email: str, token: str) -> bool:
    body = (
        "Welcome to Forr!\n\n"
        "Please verify your email address by opening this link:\n"
        f"{_link('/verify-email', token)}\n\n"
        f"The link works for {settings.EMAIL_VERIFY_EXPIRE_HOURS} hours.\n"
        "If you didn't sign up for Forr, you can ignore this email."
    )
    return await send_email(to_email, "Verify your email for Forr", body)


async def send_password_reset_email(to_email: str, token: str) -> bool:
    body = (
        "Someone asked to reset the password for your Forr account.\n\n"
        "To choose a new password, open this link:\n"
        f"{_link('/reset-password', token)}\n\n"
        f"The link works once, for {PASSWORD_RESET_EXPIRE_MINUTES} minutes.\n"
        "If you didn't ask for this, you can ignore this email; your password stays the same."
    )
    return await send_email(to_email, "Reset your Forr password", body)
