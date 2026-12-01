"""Customer orders taken in chat: checkout links, confirming payment, and telling the customer.

Flow (Site Blueprint: Checkout and Receipt cards):
  agent prices the order -> create_order() -> customer gets FRONTEND_URL/pay/<reference>
  -> checkout page starts a Paystack attempt -> customer pays -> Paystack webhook and/or the
  receipt page's check -> confirm_payment() (once) -> "Payment received" message in the chat.
"""
import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.payment import Payment
from app.services.checkout import format_naira
from app.services import channels
from app.services.channels import ChannelError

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

    try:
        await channels.send_text(business, conversation.channel, conversation.customer_identifier, text)
    except ChannelError as e:
        logger.warning(f"Payment confirmation for {payment.paystack_reference} was not delivered to the chat: {e}")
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
    if channel == "telegram" and business.telegram_bot_username:
        return f"https://t.me/{business.telegram_bot_username}"
    return None
    return None
