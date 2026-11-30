"""One business at a glance: everything the Overview page and the business cards need,
in one request (Site Blueprint: Overview and Your businesses page cards)."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.models.user import User

router = APIRouter()

ESCALATED = ("needs_human", "manual")
RECENT = 5


def period_start_for(business: Business, now: datetime) -> datetime:
    """Start of the current billing period: the subscription's, else the 1st of this month (as billing does)."""
    sub = business.subscription
    if sub and sub.current_period_start:
        return sub.current_period_start
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


@router.get("/businesses/{business_id}/overview")
async def business_overview(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id)
    )
    business = result.scalar_one_or_none()
    # Someone else's business looks exactly like a missing one.
    if not business or business.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Business not found")

    now = datetime.now(timezone.utc)
    start = period_start_for(business, now)
    in_business = Conversation.business_id == business.id
    in_period = Conversation.created_at >= start

    async def count(*conditions) -> int:
        return (await db.execute(select(func.count(Conversation.id)).where(in_business, *conditions))).scalar() or 0

    conversations = await count(in_period)
    escalated = await count(in_period, Conversation.status.in_(ESCALATED))
    unread = await count(Conversation.is_unread.is_(True))
    needs_you = await count(Conversation.status == "needs_human")

    paid = (
        await db.execute(
            select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.business_id == business.id, Payment.status == "success", Payment.paid_at >= start
            )
        )
    ).one()

    recent_conversations = (
        await db.execute(select(Conversation).where(in_business).order_by(Conversation.last_activity_at.desc()).limit(RECENT))
    ).scalars().all()
    recent_orders = (
        await db.execute(
            select(Payment).where(Payment.business_id == business.id).order_by(Payment.created_at.desc()).limit(RECENT)
        )
    ).scalars().all()

    limit = business.conversation_limit
    return {
        "business": {
            "id": str(business.id),
            "name": business.name,
            "business_type": business.business_type,
            "agent_enabled": business.agent_enabled,
            "is_telegram_connected": business.is_telegram_connected,
            "is_whatsapp_connected": business.is_whatsapp_connected,
        },
        "plan": {
            "tier": business.subscription.plan_tier if business.subscription else "free",
            "usage": conversations,
            "limit": limit,
            "limit_reached": conversations >= limit,
            "period_start": start.isoformat(),
        },
        "stats": {
            "conversations": conversations,
            "unread": unread,
            "needs_you": needs_you,
            "orders_paid": paid[0],
            "revenue_kobo": int(paid[1]),
            "escalation_rate": escalated / conversations if conversations else 0.0,
        },
        "recent_conversations": [
            {
                "id": str(c.id),
                "customer": c.customer_name or c.customer_identifier,
                "channel": c.channel,
                "status": c.status,
                "is_unread": c.is_unread,
                "last_activity_at": c.last_activity_at.isoformat() if c.last_activity_at else None,
            }
            for c in recent_conversations
        ],
        "recent_orders": [
            {
                "id": str(p.id),
                "reference": p.paystack_reference,
                "amount_kobo": p.amount,
                "currency": p.currency,
                "status": p.status,
                "customer": p.customer_identifier,
                "conversation_id": str(p.conversation_id) if p.conversation_id else None,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in recent_orders
        ],
    }
