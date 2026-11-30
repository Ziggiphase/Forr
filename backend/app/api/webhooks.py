from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID
import logging
from xml.sax.saxutils import escape

from app.database import get_db
from app.models.business import Business
from app.config import settings
from app.core.encryption import decrypt_token
from app.core.webhook_security import public_request_url, verify_twilio_signature

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

router = APIRouter()

@router.post("/twilio/whatsapp/{business_id}")
async def twilio_whatsapp_webhook(
    business_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    query = select(Business).where(Business.id == business_id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business or not business.is_whatsapp_connected:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business or integration not found")

    # Parse incoming Twilio form data
    form_data = await request.form()
    params = {key: str(value) for key, value in form_data.items()}

    # Verify the request really came from Twilio. Twilio signs the public URL it called
    # (e.g. your https ngrok domain), not the localhost URL this app sees, so rebuild that.
    signed_url = public_request_url(request, settings.PUBLIC_BASE_URL)
    if not verify_twilio_signature(
        signed_url,
        params,
        request.headers.get("x-twilio-signature"),
        decrypt_token(business.encrypted_twilio_auth_token),
    ):
        logger.warning(f"Rejected Twilio webhook with invalid signature (checked against {signed_url})")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid signature")

    # Replies must come from the number the customer wrote to; remember it if Channels didn't set it.
    to_number = form_data.get("To")
    if to_number and not business.twilio_phone_number:
        business.twilio_phone_number = str(to_number)
        await db.commit()

    sender = form_data.get("From", "Unknown")
    body = form_data.get("Body", "")
    
    logger.warning(f"📩 [WHATSAPP] Message to business '{business.name}': {body} (from {sender})")
    
    # Process via Inbox Service
    reply_text = "Sorry, I am currently unavailable."
    if body:
        # We don't have customer_name from Twilio natively unless we parse it from ProfileName
        customer_name = form_data.get("ProfileName", None)
        
        from app.services.inbox import process_incoming_message
        
        response = await process_incoming_message(
            business_id=business.id,
            channel="whatsapp",
            customer_identifier=sender,
            customer_name=customer_name,
            content=body
        )
        
        # Only reply if AI actually responded
        if response is not None:
            reply_text = response
        else:
            # If no response (manual mode), we should probably not reply anything,
            # but Twilio requires a 200 OK. Returning empty <Response></Response> is valid.
            twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response></Response>"""
            return Response(content=twiml_response, media_type="application/xml")
    
    # Twilio expects a 200 OK response with TwiML.
    twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{escape(reply_text)}</Message>
</Response>"""
    return Response(content=twiml_response, media_type="application/xml")
