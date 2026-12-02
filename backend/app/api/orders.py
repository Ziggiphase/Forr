"""Orders made through chat checkout links (Site Blueprint: Orders page, Data sheet item 2).

Orders are stored as payments for now; the blueprint's separate Order record comes with the Data step.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.models.user import User
from app.services.orders import display_status, like_term, order_code

router = APIRouter()

STATUSES = {"pending", "success", "failed"}


@router.get("/businesses/{business_id}/orders")
async def list_orders(
    business_id: UUID,
    status: str | None = Query(None, description="pending, success or failed"),
    reference: str | None = Query(None, description="All or part of an order or Paystack reference"),
    limit: int = Query(200, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    business = await db.get(Business, business_id)
    if not business or business.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Business not found")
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
        }
        for p, customer_name in rows
    ]
