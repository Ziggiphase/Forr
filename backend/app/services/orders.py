"""Customer orders taken in chat: checkout links, confirming payment, and telling the customer.

Flow (Site Blueprint: Checkout and Receipt cards):
  agent prices the order -> create_order() -> customer gets FRONTEND_URL/pay/<reference>
  -> checkout page starts a Paystack attempt -> customer pays -> Paystack webhook and/or the
  receipt page's check -> confirm_payment() (once) -> "Payment received" message in the chat.
"""
import logging
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.payment import Payment
from app.models.product import Product
from app.services.checkout import format_naira
from app.services import channels
from app.services.channels import ChannelError
from app.services.paystack import estimate_fee, fee_from, verify_transaction

logger = logging.getLogger(__name__)

# A checkout link stops working a day after the agent sends it (prices or stock may change).
LINK_LIFETIME = timedelta(hours=24)


def new_reference() -> str:
    """Long and random, so links can't be guessed."""
    return f"forr_{secrets.token_urlsafe(16)}"


def order_code(payment: Payment) -> str:
    """The short order reference customers see in the chat and on the receipt, e.g. 7K2QX9AB.
    It's the end of the link's reference (or the Paystack reference, for orders made before links)."""
    return (payment.reference or payment.paystack_reference or "")[-8:].upper()


def like_term(text: str) -> str:
    """A case-insensitive 'contains' pattern for ilike(..., escape="\\"), with % and _ taken literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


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
        items_kobo=amount_kobo,
        status="pending",
        reference=reference,
        # Replaced by each Paystack attempt's own reference when the customer starts paying.
        paystack_reference=reference,
        items=items,
    )


async def confirm_payment(db: AsyncSession, payment: Payment, paid_amount_kobo: int, fee_kobo: int | None = None) -> bool:
    """Mark the order paid if Paystack says enough was paid. Safe to call more than once.

    fee_kobo is Paystack's fee as it reported it; the business pays it out of the order.
    Returns True only the first time, when the customer is also told in the chat.
    """
    if payment.status == "success":
        return False
    if paid_amount_kobo < payment.amount:
        logger.warning(f"Payment {payment.paystack_reference} paid {paid_amount_kobo} kobo, expected {payment.amount}; leaving it pending")
        return False
    # Claim the confirmation in one statement: the webhook, the receipt page and the worker's
    # re-check can all arrive at once, and only one of them may mark it paid and take stock.
    paid_at = datetime.now(timezone.utc)
    claimed = (
        await db.execute(
            update(Payment)
            .where(Payment.id == payment.id, Payment.status != "success")
            .values(status="success", paid_at=paid_at, fee_kobo=fee_kobo if fee_kobo is not None else estimate_fee(payment.amount))
            .returning(Payment.id)
        )
    ).scalar_one_or_none()
    if claimed is None:
        await db.rollback()
        await db.refresh(payment)
        return False
    await take_stock(db, payment)
    await db.commit()
    await db.refresh(payment)
    logger.info(f"Customer payment {payment.paystack_reference} confirmed")
    try:
        await tell_customer_paid(db, payment)
    except Exception:
        # The payment is recorded either way; a failed chat message must not undo it.
        logger.exception(f"Couldn't send the payment confirmation for {payment.paystack_reference}")
    try:
        from app.services.dispatch import offer_next  # dispatch builds on this module

        await offer_next(db, payment)
    except Exception:
        # The worker offers waiting orders again shortly, so a failure here only delays it.
        await db.rollback()
        logger.exception(f"Couldn't offer order {payment.paystack_reference} to a rider")
    return True


async def take_stock(db: AsyncSession, payment: Payment) -> None:
    """Reduce each sold product's stock by the quantity paid for (part of confirming the payment).
    Stock never goes below 0; selling more than was left is logged so the owner can be told."""
    for item in payment.items or []:
        try:
            product_id = UUID(str(item.get("product_id")))
            quantity = int(item.get("quantity") or 0)
        except (TypeError, ValueError):
            continue  # an order recorded before items carried product ids
        if quantity < 1:
            continue
        before = (
            await db.execute(
                select(Product.quantity).where(Product.id == product_id, Product.business_id == payment.business_id).with_for_update()
            )
        ).scalar_one_or_none()
        if before is None:
            continue  # the product was deleted after the order
        await db.execute(update(Product).where(Product.id == product_id).values(quantity=max(before - quantity, 0)))
        if quantity > before:
            logger.warning(f"Order {payment.paystack_reference} sold {quantity} of product {product_id} but only {before} were in stock")


async def check_with_paystack(db: AsyncSession, payment: Payment) -> str | None:
    """Ask Paystack about the order's latest payment attempt and record the answer.

    Returns Paystack's status ("success", "failed", "abandoned", "ongoing", ...), or None if
    there is nothing to ask about or Paystack couldn't be reached.
    """
    if payment.status != "pending" or not payment.checkout_url:
        return None
    try:
        res = await verify_transaction(payment.paystack_reference)
    except httpx.HTTPError:
        logger.warning(f"Couldn't verify {payment.paystack_reference} with Paystack; will retry")
        return None
    data = res.get("data") or {}
    paystack_status = data.get("status")
    if paystack_status == "success":
        await confirm_payment(db, payment, int(data.get("amount") or 0), fee_from(data))
    elif paystack_status in {"failed", "abandoned", "reversed"}:
        # A new attempt is needed to try again.
        payment.checkout_url = None
        await db.commit()
    return paystack_status


async def recheck_open_payments() -> int:
    """Safety net for missed Paystack webhooks: ask Paystack about every order a customer started
    paying in the last day that is still pending. Run by the worker every few minutes.
    Returns how many were confirmed."""
    if not settings.PAYSTACK_SECRET_KEY:
        return 0  # without a key, verify_transaction is a mock that says "success" for everything
    since = datetime.now(timezone.utc) - LINK_LIFETIME - timedelta(hours=1)
    confirmed = 0
    async with async_session() as db:
        payments = (
            await db.execute(
                select(Payment).where(Payment.status == "pending", Payment.checkout_url.is_not(None), Payment.created_at > since).limit(50)
            )
        ).scalars().all()
        for payment in payments:
            if await check_with_paystack(db, payment) == "success" and payment.status == "success":
                confirmed += 1
                logger.warning(f"Payment {payment.paystack_reference} confirmed by the re-check (its webhook never arrived)")
    return confirmed


def order_page_link(payment: Payment) -> str | None:
    """The customer's order page (receipt and delivery progress); None for orders made before links."""
    return f"{checkout_link(payment.reference)}/done" if payment.reference else None


def rider_card_link(payment: Payment) -> str | None:
    """The rider card: photo, name, phone and vehicle of the rider bringing this order."""
    return f"{checkout_link(payment.reference)}/rider" if payment.reference else None


async def message_customer(db: AsyncSession, payment: Payment, text: str) -> bool:
    """Send a message in the chat the order came from and keep it in the Inbox. False if it couldn't be sent."""
    if not payment.conversation_id:
        return False
    conversation = await db.get(Conversation, payment.conversation_id)
    business = await db.get(Business, payment.business_id)
    if not conversation or not business:
        return False
    try:
        await channels.send_text(business, conversation.channel, conversation.customer_identifier, text)
    except ChannelError as e:
        logger.warning(f"Message about order {payment.paystack_reference} was not delivered to the chat: {e}")
        return False
    now = datetime.now(timezone.utc)
    db.add(Message(conversation_id=conversation.id, sender_type="ai", content=text, created_at=now))
    conversation.last_activity_at = now
    await db.commit()
    return True


def offers_pickup(business: Business | None) -> bool:
    """Customers can choose to pick up when the business has premises (not online-only) and an address."""
    return bool(business and business.address and business.service_mode != "online-remote-only")


def fulfilment_details(payment: Payment, business: Business | None, for_owner: bool = False) -> dict:
    """Delivery or pickup, as the customer chose at checkout. The phone number is only for the owner:
    public pages never show it (anyone with the link can open them)."""
    details = {
        "fulfilment": payment.fulfilment,
        "delivery_address": payment.delivery_address,
        "delivery_landmark": payment.delivery_landmark,
        "delivery_note": payment.delivery_note,
        "pickup_address": business.address if business and payment.fulfilment == "pickup" else None,
        # Empty when the business hadn't set delivery fees; 0 for pickup or free delivery.
        "delivery_fee_kobo": payment.delivery_fee_kobo,
        "delivery_area": payment.delivery_area,
    }
    if for_owner:
        details["contact_phone"] = payment.contact_phone
    return details


async def tell_customer_paid(db: AsyncSession, payment: Payment) -> None:
    """Send 'Payment received' in the chat the order came from, and keep it in the Inbox."""
    text = f"Payment received: {format_naira(payment.amount)}. Thank you! Your order reference is {order_code(payment)}."
    if payment.fulfilment == "pickup":
        business = await db.get(Business, payment.business_id)
        where = f" at {business.address}" if business and business.address else ""
        text += f" You can pick it up{where}. Show this reference when you collect it."
    elif payment.fulfilment == "delivery":
        text += " We'll message you when a rider is on the way."
    await message_customer(db, payment, text)


async def chat_link(business: Business, channel: str | None) -> str | None:
    """A link that opens the business's chat, for the receipt's 'Back to chat' button."""
    if channel == "whatsapp" and business.twilio_phone_number:
        digits = "".join(ch for ch in business.twilio_phone_number if ch.isdigit())
        return f"https://wa.me/{digits}" if digits else None
    if channel == "telegram" and business.telegram_bot_username:
        return f"https://t.me/{business.telegram_bot_username}"
    return None
