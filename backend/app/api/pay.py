"""Public checkout for customers (Site Blueprint: Checkout and Receipt cards).

No login: the random reference in the link is the key. Responses carry order data only,
never the customer's phone number or chat ID.
"""
import logging
import secrets

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.services.delivery import D, DeliveryError, change_delivery, delivery_summary
from app.services.orders import chat_link, check_with_paystack, display_status, order_code
from app.services.paystack import initialize_transaction

logger = logging.getLogger(__name__)

router = APIRouter()


async def _order(db: AsyncSession, reference: str) -> Payment:
    payment = (await db.execute(select(Payment).where(Payment.reference == reference))).scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="We couldn't find that order.")
    return payment


async def _summary(db: AsyncSession, payment: Payment, include_chat_link: bool = False) -> dict:
    business = await db.get(Business, payment.business_id)
    channel = None
    if payment.conversation_id:
        conversation = await db.get(Conversation, payment.conversation_id)
        channel = conversation.channel if conversation else None
    return {
        "reference": payment.reference,
        "business_name": business.name if business else "",
        "items": payment.items or [],
        "amount_kobo": payment.amount,
        "status": display_status(payment),
        "created_at": payment.created_at.isoformat() if payment.created_at else None,
        "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
        "chat_link": await chat_link(business, channel) if include_chat_link and business else None,
        "order_reference": order_code(payment),
        **delivery_summary(payment),
    }


@router.get("/pay/{reference}")
async def read_order(reference: str, db: AsyncSession = Depends(get_db)):
    return await _summary(db, await _order(db, reference))


class StartPayment(BaseModel):
    email: EmailStr


@router.post("/pay/{reference}/start")
async def start_payment(reference: str, body: StartPayment, db: AsyncSession = Depends(get_db)):
    """Open a Paystack payment for this order and return Paystack's page to send the customer to."""
    payment = await _order(db, reference)
    status = display_status(payment)
    if status == "success":
        raise HTTPException(status_code=409, detail="This order is already paid.")
    if status == "expired":
        raise HTTPException(status_code=410, detail="This link has expired. Ask in the chat for a new one.")

    email = str(body.email).lower()
    # Reloading the page shouldn't start a second payment: reuse the open one for the same email.
    if payment.checkout_url and payment.customer_email == email:
        return {"authorization_url": payment.checkout_url}

    business = await db.get(Business, payment.business_id)
    # Each attempt needs its own Paystack reference; the link's reference stays the same.
    attempt_ref = f"{payment.reference}-{secrets.token_hex(3)}"
    try:
        res = await initialize_transaction(
            email=email,
            amount=payment.amount,
            metadata={"type": "customer_checkout", "order_reference": payment.reference, "business_id": str(payment.business_id)},
            subaccount=business.paystack_subaccount_code if business else None,
            callback_url=f"{settings.FRONTEND_URL.rstrip('/')}/pay/{payment.reference}/done",
            reference=attempt_ref,
        )
    except httpx.HTTPError:
        logger.exception(f"Paystack initialize failed for order {payment.reference}")
        raise HTTPException(status_code=502, detail="Payment is unavailable right now. Please try again shortly.")
    if not res.get("status"):
        raise HTTPException(status_code=502, detail="Payment is unavailable right now. Please try again shortly.")

    payment.paystack_reference = res["data"].get("reference") or attempt_ref
    payment.checkout_url = res["data"]["authorization_url"]
    payment.customer_email = email
    await db.commit()
    return {"authorization_url": payment.checkout_url}


@router.get("/pay/{reference}/status")
async def payment_status(reference: str, db: AsyncSession = Depends(get_db)):
    """For the receipt page: ask Paystack about the latest attempt, so 'paid' is never shown
    just because Paystack redirected the customer back."""
    payment = await _order(db, reference)
    paystack_status = await check_with_paystack(db, payment)
    failed = paystack_status in {"failed", "abandoned", "reversed"}
    summary = await _summary(db, payment, include_chat_link=True)
    if failed and summary["status"] == "pending":
        summary["status"] = "failed"
    return summary


@router.post("/pay/{reference}/received")
async def confirm_received(reference: str, db: AsyncSession = Depends(get_db)):
    """The customer confirms they got their order from the rider: the order is complete.
    Tapping twice is fine."""
    payment = await _order(db, reference)
    if payment.delivery_status != D.RECEIVED:
        try:
            await change_delivery(db, payment, D.RECEIVED)
        except DeliveryError:
            raise HTTPException(status_code=409, detail="This order isn't out for delivery yet.")
    return await _summary(db, payment, include_chat_link=True)
