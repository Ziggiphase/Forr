"""Customer orders taken in chat: checkout links, confirming payment, and telling the customer.

Flow (Site Blueprint: Checkout and Receipt cards):
  agent prices the order -> create_order() -> customer gets FRONTEND_URL/pay/<reference>
  -> checkout page starts a Paystack attempt -> customer pays -> Paystack webhook and/or the
  receipt page's check -> confirm_payment() (once) -> "Payment received" message in the chat.
"""
import logging
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.encryption import decrypt_token
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.payment import Payment
from app.services.checkout import format_naira
from app.services.messaging import send_telegram_message, send_whatsapp_message

logger = logging.getLogger(__name__)

# A checkout link stops working a day after the agent sends it (prices or stock may change).
LINK_LIFETIME = timedelta(hours=24)


def new_reference() -> str:
    """Long and random, so links can't be guessed."""
    return f"forr_{secrets.token_urlsafe(16)}"


def checkout_link(reference: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/pay/{reference}"


def display_status(payment: Payment, now: datetime | None = None) -> str:
    """pending / success / failed, plus 'expired' for an unpaid link past its lifetime."""
    now = now or datetime.now(timezone.utc)
    if payment.status == "pending" and payment.created_at and payment.created_at < now - LINK_LIFETIME:
        return "expired"
    return payment.status


def create_order(business_id, conversation_id, customer_identifier, amount_kobo: int, items: list[dict]) -> Payment:
    reference = new_reference()
    return Payment(
        business_id=business_id,
        conversation_id=conversation_id,
        customer_identifier=customer_identifier,
        amount=amount_kobo,
        status="pending",
        reference=reference,
        # Replaced by each Paystack attempt's own reference when the customer starts paying.
        paystack_reference=reference,
        items=items,
    )


async def confirm_payment(db: AsyncSession, payment: Payment, paid_amount_kobo: int) -> bool:
    """Mark the order paid if Paystack says enough was paid. Safe to call more than once.

    Returns True only the first time, when the customer is also told in the chat.
    """
    if payment.status == "success":
        return False
    if paid_amount_kobo < payment.amount:
        logger.warning(f"Payment {payment.paystack_reference} paid {paid_amount_kobo} kobo, expected {payment.amount}; leaving it pending")
        return False
    payment.status = "success"
    payment.paid_at = datetime.now(timezone.utc)
    await db.commit()
    logger.info(f"Customer payment {payment.paystack_reference} confirmed")
    try:
        await tell_customer_paid(db, payment)
    except Exception:
        # The payment is recorded either way; a failed chat message must not undo it.
        logger.exception(f"Couldn't send the payment confirmation for {payment.paystack_reference}")
    return True


async def tell_customer_paid(db: AsyncSession, payment: Payment) -> None:
    """Send 'Payment received' in the chat the order came from, and keep it in the Inbox."""
    if not payment.conversation_id:
        return
    conversation = await db.get(Conversation, payment.conversation_id)
    business = await db.get(Business, payment.business_id)
    if not conversation or not business:
        return
    text = f"Payment received: {format_naira(payment.amount)}. Thank you! Your order reference is {(payment.reference or payment.paystack_reference)[-8:].upper()}."

    res = None
    if conversation.channel == "telegram" and business.is_telegram_connected:
        res = await send_telegram_message(decrypt_token(business.encrypted_telegram_token), conversation.customer_identifier, text)
    elif conversation.channel == "whatsapp" and business.is_whatsapp_connected and business.twilio_phone_number:
        res = await send_whatsapp_message(
            sid=decrypt_token(business.encrypted_twilio_sid),
            auth_token=decrypt_token(business.encrypted_twilio_auth_token),
            from_number=business.twilio_phone_number,
            to_number=conversation.customer_identifier,
            text=text,
        )
    if res is None or res.status_code not in (200, 201):
        logger.warning(f"Payment confirmation for {payment.paystack_reference} was not delivered to the chat")
        return
    now = datetime.now(timezone.utc)
    db.add(Message(conversation_id=conversation.id, sender_type="ai", content=text, created_at=now))
    conversation.last_activity_at = now
    await db.commit()


async def chat_link(business: Business, channel: str | None) -> str | None:
    """A link that opens the business's chat, for the receipt's 'Back to chat' button."""
    if channel == "whatsapp" and business.twilio_phone_number:
        digits = "".join(ch for ch in business.twilio_phone_number if ch.isdigit())
        return f"https://wa.me/{digits}" if digits else None
    if channel == "telegram" and business.is_telegram_connected:
        try:
            token = decrypt_token(business.encrypted_telegram_token)
            async with httpx.AsyncClient(timeout=4.0) as client:
                res = await client.get(f"https://api.telegram.org/bot{token}/getMe")
            username = res.json().get("result", {}).get("username") if res.status_code == 200 else None
            return f"https://t.me/{username}" if username else None
        except Exception:
            return None
    return None
