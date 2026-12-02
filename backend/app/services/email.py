"""Sending email. Every email Forr sends goes through send_email().

Three ways, tried in this order:
1. Brevo's email API over HTTPS (BREVO_API_KEY). Used in production: free hosts such as
   Render block the SMTP ports, so mail has to leave over HTTPS.
2. Gmail SMTP (SMTP_USER / SMTP_PASS). Fine on your own machine.
3. Neither set (local development): the email is written to the server log instead, so
   verification and reset links can still be followed.
"""
import asyncio
import logging
import smtplib
from email.message import EmailMessage

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def _sender() -> str | None:
    return settings.EMAIL_FROM or settings.SMTP_USER


async def _send_brevo(to_email: str, subject: str, body: str, reply_to: str | None) -> None:
    payload = {
        "sender": {"email": _sender(), "name": settings.EMAIL_FROM_NAME},
        "to": [{"email": to_email}],
        "subject": subject,
        "textContent": body,
    }
    if reply_to:
        payload["replyTo"] = {"email": reply_to}
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.post(BREVO_URL, json=payload, headers={"api-key": settings.BREVO_API_KEY, "accept": "application/json"})
    if res.status_code not in (200, 201, 202):
        raise RuntimeError(f"Brevo refused the email: {res.status_code} {res.text[:300]}")


def _send_smtp(to_email: str, subject: str, body: str, reply_to: str | None) -> None:
    message = EmailMessage()
    message["From"] = settings.SMTP_USER
    message["To"] = to_email
    message["Subject"] = subject
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(body)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASS)
        server.send_message(message)


async def send_email(to_email: str, subject: str, body: str, reply_to: str | None = None) -> bool:
    """Send a plain-text email. Returns True if it was handed to the mail service."""
    try:
        if settings.BREVO_API_KEY and _sender():
            await _send_brevo(to_email, subject, body, reply_to)
        elif settings.SMTP_USER and settings.SMTP_PASS:
            # smtplib blocks, so run it off the event loop.
            await asyncio.to_thread(_send_smtp, to_email, subject, body, reply_to)
        else:
            logger.warning("Email is not configured; email not sent.\nTo: %s\nSubject: %s\n\n%s", to_email, subject, body)
            return False
    except Exception:
        logger.exception("Failed to send email to %s: %s", to_email, subject)
        return False
    logger.info("Email sent to %s: %s", to_email, subject)
    return True
