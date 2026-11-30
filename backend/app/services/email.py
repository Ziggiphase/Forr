"""Sending email. Every email Forr sends goes through send_email().

Uses Gmail SMTP with SMTP_USER / SMTP_PASS from the root .env. Without them (local
development), the email is written to the server log instead, so verification and
reset links can still be followed.
"""
import asyncio
import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _send_sync(message: EmailMessage) -> None:
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASS)
        server.send_message(message)


async def send_email(to_email: str, subject: str, body: str, reply_to: str | None = None) -> bool:
    """Send a plain-text email. Returns True if it was handed to the mail server."""
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        logger.warning("SMTP is not configured; email not sent.\nTo: %s\nSubject: %s\n\n%s", to_email, subject, body)
        return False

    message = EmailMessage()
    message["From"] = settings.SMTP_USER
    message["To"] = to_email
    message["Subject"] = subject
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(body)

    try:
        # smtplib blocks, so run it off the event loop.
        await asyncio.to_thread(_send_sync, message)
        logger.info("Email sent to %s: %s", to_email, subject)
        return True
    except Exception:
        logger.exception("Failed to send email to %s: %s", to_email, subject)
        return False
