"""The public contact form (Site Blueprint: Contact page, Data sheet item 7)."""
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.config import settings
from app.services.email import send_email

logger = logging.getLogger(__name__)

router = APIRouter()


class ContactMessage(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    message: str = Field(..., min_length=10, max_length=5000)


@router.post("")
async def send_contact_message(body: ContactMessage):
    to = settings.CONTACT_EMAIL or settings.SMTP_USER
    if not to:
        # Development without email set up: keep the message in the log rather than lose it.
        logger.warning("Contact message (no CONTACT_EMAIL set) from %s <%s>:\n%s", body.name, body.email, body.message)
        return {"msg": "Message received"}

    sent = await send_email(
        to,
        f"Forr contact form: {body.name}",
        f"From: {body.name} <{body.email}>\n\n{body.message}",
        reply_to=body.email,
    )
    if not sent and settings.SMTP_USER:
        raise HTTPException(status_code=503, detail="We couldn't send your message right now. Please try again later.")
    return {"msg": "Message received"}
