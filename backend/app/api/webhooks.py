"""Channel webhooks (roadmap 13b): check the sender, record the message, answer straight away.

The reply is produced and sent by the worker (app/worker.py), so a slow AI call can never make
Twilio or Telegram time out and deliver the same message again.
"""
import hmac
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.config import settings
from app.core.encryption import decrypt_token
from app.core.webhook_security import public_request_url, verify_twilio_signature
from app.database import get_db
from app.models.business import Business
from app.services import queue, rider_bot
from app.services.channels import parse_telegram_update, parse_twilio_form, telegram_secret

logger = logging.getLogger(__name__)

router = APIRouter()

EMPTY_TWIML = '<?xml version="1.0" encoding="UTF-8"?>\n<Response></Response>'


@router.post("/twilio/whatsapp/{business_id}")
async def twilio_whatsapp_webhook(business_id: UUID, request: Request, db: AsyncSession = Depends(get_db)):
    business = (await db.execute(select(Business).where(Business.id == business_id))).scalar_one_or_none()
    if not business or not business.is_whatsapp_connected:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business or integration not found")

    form_data = await request.form()
    params = {key: str(value) for key, value in form_data.items()}

    # Verify the request really came from Twilio. Twilio signs the public URL it called
    # (e.g. your https ngrok domain), not the localhost URL this app sees, so rebuild that.
    signed_url = public_request_url(request, settings.PUBLIC_BASE_URL)
    if not verify_twilio_signature(
        signed_url, params, request.headers.get("x-twilio-signature"), decrypt_token(business.encrypted_twilio_auth_token)
    ):
        logger.warning(f"Rejected Twilio webhook with invalid signature (checked against {signed_url})")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid signature")

    # Replies must come from the number the customer wrote to (otherwise Twilio refuses them with
    # error 63007). The request is signed, so this number is trustworthy: it wins over a typed-in one.
    to_number = params.get("To")
    if to_number and to_number != business.twilio_phone_number:
        if business.twilio_phone_number:
            logger.warning(f"Business {business.id}: replies now come from {to_number} (was {business.twilio_phone_number})")
        business.twilio_phone_number = to_number
        await db.commit()

    message = parse_twilio_form(params)
    if message:
        await queue.enqueue(db, business.id, message)
    # Empty TwiML: the worker sends the reply through Twilio's API once it's ready.
    return Response(content=EMPTY_TWIML, media_type="application/xml")


@router.post("/telegram/{business_id}")
async def telegram_webhook(business_id: UUID, request: Request, db: AsyncSession = Depends(get_db)):
    # Telegram echoes the secret Forr gave it when the webhook was set (channels.telegram_point_webhook).
    given = request.headers.get("x-telegram-bot-api-secret-token") or ""
    if not hmac.compare_digest(given, telegram_secret(business_id)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid secret")
    business = await db.get(Business, business_id)
    if not business or not business.is_telegram_connected:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business or integration not found")

    message = parse_telegram_update(await request.json())
    if message:
        await queue.enqueue(db, business.id, message)
    return {"ok": True}


@router.post("/rider-bot")
async def rider_bot_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Messages riders send the Forr Riders bot (services/rider_bot.py). Answered straight away:
    no AI, just short database steps. Always 200, so a bad message isn't delivered again."""
    given = request.headers.get("x-telegram-bot-api-secret-token") or ""
    if not rider_bot.enabled() or not hmac.compare_digest(given, rider_bot.webhook_secret()):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid secret")
    try:
        await rider_bot.handle_update(db, await request.json())
    except Exception:
        await db.rollback()
        logger.exception("Rider bot update failed")
    return {"ok": True}
