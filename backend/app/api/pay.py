"""Public checkout for customers (Site Blueprint: Checkout and Receipt cards).

No login: the random reference in the link is the key. Responses carry order data only,
never the customer's phone number or chat ID.
"""
import logging
import secrets
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.media import Media
from app.models.payment import Payment
from app.models.rider import Rider
from app.services.delivery_pricing import DeliveryFeeError, pricing_of, public_pricing, quote
from app.services.delivery import CARD_OPEN, D, DeliveryError, change_delivery, delivery_summary
from app.services.orders import chat_link, check_with_paystack, display_status, fulfilment_details, offers_pickup, order_code
from app.services.paystack import initialize_transaction

logger = logging.getLogger(__name__)

router = APIRouter()


def items_total(payment: Payment) -> int:
    """The items' total without delivery (orders made before delivery fees only have amount)."""
    return payment.items_kobo if payment.items_kobo is not None else payment.amount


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
        "items_kobo": items_total(payment),
        # The area picker, while the customer can still choose; the receipt shows the fee paid instead.
        "delivery_pricing": public_pricing(business) if display_status(payment) == "pending" else None,
        "status": display_status(payment),
        "created_at": payment.created_at.isoformat() if payment.created_at else None,
        "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
        "chat_link": await chat_link(business, channel) if include_chat_link and business else None,
        "order_reference": order_code(payment),
        **delivery_summary(payment),
        **fulfilment_details(payment, business),
        "offers_pickup": offers_pickup(business),
        "shop_address": business.address if offers_pickup(business) else None,  # where to pick up, before choosing
        "rider_photo": await _rider_photo_id(db, payment),
    }


async def _rider_photo_id(db: AsyncSession, payment: Payment) -> str | None:
    """The id of the rider's current photo, so the page's photo address changes when the photo does."""
    media = await _rider_photo(db, payment)
    return str(media.id) if media else None


async def _rider_photo(db: AsyncSession, payment: Payment) -> Media | None:
    """The photo of the rider bringing this order, only while the rider card is open."""
    if not payment.rider_id or payment.delivery_status not in CARD_OPEN:
        return None
    rider = await db.get(Rider, payment.rider_id)
    if rider is None or rider.photo_id is None:
        return None
    return await db.get(Media, rider.photo_id)


@router.get("/pay/{reference}")
async def read_order(reference: str, db: AsyncSession = Depends(get_db)):
    return await _summary(db, await _order(db, reference))


class StartPayment(BaseModel):
    email: EmailStr
    fulfilment: Literal["delivery", "pickup"]
    address: str | None = Field(default=None, max_length=300)
    landmark: str | None = Field(default=None, max_length=150)
    phone: str = Field(min_length=7, max_length=20)
    # A delivery area's id from delivery_pricing, or "elsewhere". Only asked when the shop set fees.
    area: str | None = Field(default=None, max_length=20)
    note: str | None = Field(default=None, max_length=300)

    @field_validator("address", "landmark", "phone", "note", mode="before")
    @classmethod
    def strip(cls, v):
        if isinstance(v, str):
            v = " ".join(v.split())
            return v or None
        return v

    @field_validator("phone")
    @classmethod
    def phone_digits(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if not 7 <= len(digits) <= 15 or any(ch not in "0123456789+ -()" for ch in v):
            raise ValueError("Enter a phone number the rider can call.")
        return v

    @model_validator(mode="after")
    def address_for_delivery(self):
        if self.fulfilment == "delivery" and (not self.address or len(self.address) < 8):
            raise ValueError("Enter the full delivery address: house number, street and area.")
        return self


@router.post("/pay/{reference}/start")
async def start_payment(reference: str, body: StartPayment, db: AsyncSession = Depends(get_db)):
    """Open a Paystack payment for this order and return Paystack's page to send the customer to."""
    payment = await _order(db, reference)
    status = display_status(payment)
    if status == "success":
        raise HTTPException(status_code=409, detail="This order is already paid.")
    if status == "expired":
        raise HTTPException(status_code=410, detail="This link has expired. Ask in the chat for a new one.")

    business = await db.get(Business, payment.business_id)
    if body.fulfilment == "pickup" and not offers_pickup(business):
        raise HTTPException(status_code=400, detail="This shop only delivers. Enter a delivery address.")
    # Saved on every attempt, so the details used are the last ones the customer gave before paying.
    payment.fulfilment = body.fulfilment
    payment.delivery_address = body.address if body.fulfilment == "delivery" else None
    payment.delivery_landmark = body.landmark if body.fulfilment == "delivery" else None
    payment.contact_phone = body.phone
    payment.delivery_note = body.note

    # The total is the items plus delivery to the chosen area, priced here from the shop's list.
    items_kobo = items_total(payment)
    pricing = pricing_of(business)
    fee, area = None, None
    if pricing is not None:
        fee = 0
        if body.fulfilment == "delivery":
            try:
                fee, area = quote(pricing, body.area, items_kobo)
            except DeliveryFeeError as e:
                raise HTTPException(status_code=400, detail=str(e))
    previous_amount = payment.amount
    payment.items_kobo = items_kobo
    payment.delivery_fee_kobo = fee
    payment.delivery_area = area
    payment.amount = items_kobo + (fee or 0)

    email = str(body.email).lower()
    # Reloading the page shouldn't start a second payment: reuse the open one for the same email
    # and total (a Paystack payment's amount is fixed, so a new area or pickup needs a new one).
    if payment.checkout_url and payment.customer_email == email and payment.amount == previous_amount:
        await db.commit()
        return {"authorization_url": payment.checkout_url}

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


@router.get("/pay/{reference}/rider")
async def rider_card(reference: str, db: AsyncSession = Depends(get_db)):
    """The rider card the chat links to: who is bringing the order. The rider's details are the
    ones the customer was told; it closes once the customer confirms they got the order."""
    payment = await _order(db, reference)
    if not payment.rider:
        raise HTTPException(status_code=404, detail="No rider has been given this order yet.")
    if payment.delivery_status not in CARD_OPEN:
        raise HTTPException(status_code=410, detail="This delivery is complete, so the rider's details are no longer shown.")
    business = await db.get(Business, payment.business_id)
    return {
        "reference": payment.reference,
        "order_reference": order_code(payment),
        "business_name": business.name if business else "",
        "delivery_status": payment.delivery_status,
        "rider": payment.rider,
        "rider_photo": await _rider_photo_id(db, payment),
    }


@router.get("/pay/{reference}/rider/photo")
async def rider_card_photo(reference: str, db: AsyncSession = Depends(get_db)):
    media = await _rider_photo(db, await _order(db, reference))
    if media is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    # The page adds ?v=<photo id>, so a new photo gets a new address. Private and short anyway:
    # the photo stops being shown once the order is received.
    return Response(content=media.data, media_type=media.content_type, headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})
