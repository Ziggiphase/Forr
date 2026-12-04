"""Orders made through chat checkout links (Site Blueprint: Orders page, Data sheet item 2).

Orders are stored as payments for now; the blueprint's separate Order record comes with the Data step.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_owned_business
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.delivery_offer import DeliveryOffer
from app.models.payment import Payment
from app.models.rider import Rider
from app.services import dispatch
from app.services.delivery import OWNER_STEPS, DeliveryError, change_delivery, collecting, delivery_summary
from app.services.orders import display_status, fulfilment_details, like_term, order_code

router = APIRouter()

STATUSES = {"pending", "success", "failed"}


@router.get("/businesses/{business_id}/orders")
async def list_orders(
    business_id: UUID,
    status: str | None = Query(None, description="pending, success or failed"),
    reference: str | None = Query(None, description="All or part of an order or Paystack reference"),
    limit: int = Query(200, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business),
):
    if status is not None and status not in STATUSES:
        raise HTTPException(status_code=400, detail="Unknown status")

    query = (
        select(Payment, Conversation.customer_name)
        .outerjoin(Conversation, Conversation.id == Payment.conversation_id)
        .where(Payment.business_id == business_id)
        .order_by(Payment.created_at.desc())
        .limit(limit)
    )
    if status:
        query = query.where(Payment.status == status)
    if reference and reference.strip():
        term = like_term(reference.strip())
        query = query.where(or_(Payment.reference.ilike(term, escape="\\"), Payment.paystack_reference.ilike(term, escape="\\")))
    rows = (await db.execute(query)).all()
    # Orders offered to a rider who hasn't answered yet (automatic dispatch).
    offered = {
        payment_id: (name, expires_at)
        for payment_id, name, expires_at in (
            await db.execute(
                select(DeliveryOffer.payment_id, Rider.name, DeliveryOffer.expires_at)
                .join(Rider, Rider.id == DeliveryOffer.rider_id)
                .where(DeliveryOffer.status == "pending", DeliveryOffer.payment_id.in_([p.id for p, _ in rows]))
            )
        ).all()
    } if rows else {}
    return [
        {
            "id": str(p.id),
            "order_reference": order_code(p),
            "paystack_reference": p.paystack_reference,
            "amount_kobo": p.amount,
            "currency": p.currency,
            "status": display_status(p),
            "customer": customer_name or (p.customer_identifier or "").replace("whatsapp:", "") or None,
            "conversation_id": str(p.conversation_id) if p.conversation_id else None,
            "items": p.items or [],
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            "fee_kobo": p.fee_kobo,
            "payout_kobo": p.amount - p.fee_kobo if p.fee_kobo is not None else None,
            **delivery_summary(p),
            **fulfilment_details(p, business, for_owner=True),
            "offered_to": offered[p.id][0] if p.id in offered else None,
            "offer_expires_at": offered[p.id][1].isoformat() if p.id in offered else None,
            "awaiting_rider_since": p.awaiting_rider_since.isoformat() if p.awaiting_rider_since else None,
        }
        for p, customer_name in rows
    ]


class DeliveryUpdate(BaseModel):
    status: str  # preparing, with_rider or delivered; received for a pickup order collected
    rider_id: UUID | None = None


@router.post("/businesses/{business_id}/orders/{order_id}/delivery")
async def update_delivery(
    order_id: UUID,
    body: DeliveryUpdate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business),
):
    """Owner moves a paid order along: rider assigned, handed to the rider, or delivered.
    The customer is told in their chat at each step. Only the customer can confirm receipt."""
    payment = await db.get(Payment, order_id)
    if payment is None or payment.business_id != business.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if body.status not in OWNER_STEPS and not collecting(payment, body.status):
        raise HTTPException(status_code=400, detail="Unknown delivery step")
    rider = None
    if body.rider_id:
        rider = await db.get(Rider, body.rider_id)
        if rider is None or rider.owner_id != business.owner_id:
            raise HTTPException(status_code=404, detail="Rider not found")
    try:
        await dispatch.cancel_offers(db, payment)  # the owner decides: any offer waiting is withdrawn
        await change_delivery(db, payment, body.status, rider, by_owner=True)
    except DeliveryError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return {"id": str(payment.id), "order_reference": order_code(payment), **delivery_summary(payment)}
