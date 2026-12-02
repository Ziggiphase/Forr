"""Admin area (Site Blueprint: Admin pages). Admins only: anyone else gets a 404.

Every change an admin makes is written to the audit log with who, what, which record and why.
Admins see settings and numbers, never the contents of customers' messages.
"""
import logging
from datetime import date, datetime, time, timezone
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin
from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.models.product import Product
from app.models.usage_event import UsageEvent
from app.models.user import User
from app.services.orders import confirm_payment, display_status
from app.services.paystack import fee_from, verify_transaction

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_admin)])


def month_start() -> datetime:
    return datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def plan_of(business: Business) -> str:
    return business.subscription.plan_tier if business.subscription else "free"


class Reason(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500)


def audit(db: AsyncSession, admin: User, action: str, target_type: str, target_id, reason: str | None) -> None:
    db.add(AuditLog(actor_id=admin.id, action=action, target_type=target_type, target_id=str(target_id), reason=reason))


# ---- Overview -----------------------------------------------------------------------

@router.get("/admin/stats")
async def stats(db: AsyncSession = Depends(get_db)):
    start = month_start()
    businesses = (await db.execute(select(Business).options(selectinload(Business.subscription)))).scalars().all()
    by_plan: dict[str, int] = {"free": 0, "pro": 0, "premium": 0}
    for b in businesses:
        by_plan[plan_of(b)] = by_plan.get(plan_of(b), 0) + 1
    paid = (
        await db.execute(select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "success", Payment.paid_at >= start))
    ).one()
    recent = (await db.execute(select(User).order_by(User.created_at.desc()).limit(5))).scalars().all()
    return {
        "users": (await db.execute(select(func.count(User.id)))).scalar() or 0,
        "businesses": len(businesses),
        "businesses_by_plan": by_plan,
        "conversations_this_month": (await db.execute(select(func.count(Conversation.id)).where(Conversation.created_at >= start))).scalar() or 0,
        "tokens_this_month": int((await db.execute(select(func.coalesce(func.sum(UsageEvent.total_tokens), 0)).where(UsageEvent.created_at >= start))).scalar() or 0),
        "payments_this_month": {
            "paid_count": paid[0],
            "paid_kobo": int(paid[1]),
            "failed_count": (await db.execute(select(func.count(Payment.id)).where(Payment.status == "failed", Payment.created_at >= start))).scalar() or 0,
        },
        "recent_signups": [
            {"id": str(u.id), "name": u.name, "email": u.email, "verified": u.is_email_verified, "created_at": u.created_at.isoformat() if u.created_at else None}
            for u in recent
        ],
    }


# ---- Users ----------------------------------------------------------------------------

def user_row(u: User, business_count: int) -> dict:
    return {
        "id": str(u.id),
        "name": u.name,
        "email": u.email,
        "verified": u.is_email_verified,
        "role": u.role,
        "status": u.status,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "businesses": business_count,
    }


@router.get("/admin/users")
async def list_users(q: str | None = Query(None, max_length=100), db: AsyncSession = Depends(get_db)):
    counts = select(Business.owner_id, func.count(Business.id).label("n")).group_by(Business.owner_id).subquery()
    query = select(User, func.coalesce(counts.c.n, 0)).outerjoin(counts, counts.c.owner_id == User.id).order_by(User.created_at.desc()).limit(200)
    if q:
        like = f"%{q.strip()}%"
        query = query.where(or_(User.name.ilike(like), User.email.ilike(like)))
    return [user_row(u, n) for u, n in (await db.execute(query)).all()]


@router.get("/admin/users/{user_id}")
async def read_user(user_id: UUID, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    businesses = (
        await db.execute(select(Business).options(selectinload(Business.subscription)).where(Business.owner_id == user.id))
    ).scalars().all()
    return {
        **user_row(user, len(businesses)),
        "business_list": [{"id": str(b.id), "name": b.name, "plan": plan_of(b), "agent_enabled": b.agent_enabled} for b in businesses],
    }


async def _set_status(user_id: UUID, status: str, body: Reason, admin: User, db: AsyncSession) -> dict:
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You can't suspend your own account.")
    if user.role == "admin":
        raise HTTPException(status_code=400, detail="Admins can't be suspended from here.")
    user.status = status
    audit(db, admin, "suspend_user" if status == "suspended" else "unsuspend_user", "user", user.id, body.reason.strip())
    await db.commit()
    return user_row(user, 0) | {"businesses": None}


@router.post("/admin/users/{user_id}/suspend")
async def suspend_user(user_id: UUID, body: Reason, admin: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    return await _set_status(user_id, "suspended", body, admin, db)


@router.post("/admin/users/{user_id}/unsuspend")
async def unsuspend_user(user_id: UUID, body: Reason, admin: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    return await _set_status(user_id, "active", body, admin, db)


# ---- Businesses -----------------------------------------------------------------------

@router.get("/admin/businesses")
async def list_businesses(q: str | None = Query(None, max_length=100), db: AsyncSession = Depends(get_db)):
    start = month_start()
    usage = (
        select(Conversation.business_id, func.count(Conversation.id).label("n"))
        .where(Conversation.created_at >= start)
        .group_by(Conversation.business_id)
        .subquery()
    )
    tokens = (
        select(UsageEvent.business_id, func.sum(UsageEvent.total_tokens).label("n"))
        .group_by(UsageEvent.business_id)
        .subquery()
    )
    query = (
        select(Business, User.email, func.coalesce(usage.c.n, 0), func.coalesce(tokens.c.n, 0))
        .join(User, User.id == Business.owner_id)
        .outerjoin(usage, usage.c.business_id == Business.id)
        .outerjoin(tokens, tokens.c.business_id == Business.id)
        .options(selectinload(Business.subscription))
        .order_by(Business.created_at.desc())
        .limit(200)
    )
    if q:
        like = f"%{q.strip()}%"
        query = query.where(or_(Business.name.ilike(like), User.email.ilike(like)))
    return [
        {
            "id": str(b.id),
            "name": b.name,
            "owner_email": owner_email,
            "plan": plan_of(b),
            "channels": [c for c, on in (("WhatsApp", b.is_whatsapp_connected), ("Telegram", b.is_telegram_connected)) if on],
            "agent_enabled": b.agent_enabled,
            "conversations_this_month": n,
            "limit": b.conversation_limit,
            "tokens_used": int(tokens_used),
        }
        for b, owner_email, n, tokens_used in (await db.execute(query)).all()
    ]


@router.get("/admin/businesses/{business_id}")
async def read_business(business_id: UUID, db: AsyncSession = Depends(get_db)):
    """Read-only summary: settings and counts, never message contents."""
    b = (await db.execute(select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id))).scalar_one_or_none()
    if not b:
        raise HTTPException(status_code=404, detail="Business not found")
    owner = await db.get(User, b.owner_id)

    async def count(model, *where):
        return (await db.execute(select(func.count(model.id)).where(*where))).scalar() or 0

    return {
        "id": str(b.id),
        "name": b.name,
        "business_type": b.business_type,
        "address": b.address,
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "owner": {"id": str(owner.id), "name": owner.name, "email": owner.email, "status": owner.status} if owner else None,
        "plan": plan_of(b),
        "limit": b.conversation_limit,
        "conversations_this_month": await count(Conversation, Conversation.business_id == b.id, Conversation.created_at >= month_start()),
        "conversations_total": await count(Conversation, Conversation.business_id == b.id),
        "products": await count(Product, Product.business_id == b.id),
        "orders_paid": await count(Payment, Payment.business_id == b.id, Payment.status == "success"),
        "channels": {"whatsapp": b.is_whatsapp_connected, "telegram": b.is_telegram_connected},
        "payout_connected": bool(b.paystack_subaccount_code),
        "agent_enabled": b.agent_enabled,
        "tokens_used": int((await db.execute(select(func.coalesce(func.sum(UsageEvent.total_tokens), 0)).where(UsageEvent.business_id == b.id))).scalar() or 0),
    }


@router.post("/admin/businesses/{business_id}/agent-off")
async def turn_agent_off(business_id: UUID, body: Reason, admin: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    """Emergency stop (e.g. abuse). The owner can turn it back on from AI Agent."""
    b = await db.get(Business, business_id)
    if not b:
        raise HTTPException(status_code=404, detail="Business not found")
    b.agent_enabled = False
    audit(db, admin, "agent_off", "business", b.id, body.reason.strip())
    await db.commit()
    return {"agent_enabled": False}


# ---- Payments ---------------------------------------------------------------------------

@router.get("/admin/payments")
async def list_payments(
    status: str | None = Query(None),
    date_from: date | None = Query(None, alias="from"),
    date_to: date | None = Query(None, alias="to"),
    db: AsyncSession = Depends(get_db),
):
    query = select(Payment, Business.name).join(Business, Business.id == Payment.business_id).order_by(Payment.created_at.desc()).limit(300)
    if status in {"pending", "success", "failed"}:
        query = query.where(Payment.status == status)
    if date_from:
        query = query.where(Payment.created_at >= datetime.combine(date_from, time.min, tzinfo=timezone.utc))
    if date_to:
        query = query.where(Payment.created_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc))
    return [
        {
            "id": str(p.id),
            "type": "Customer checkout",  # plan payments aren't recorded as payments yet
            "business": name,
            "business_id": str(p.business_id),
            "amount_kobo": p.amount,
            "status": display_status(p),
            "paystack_reference": p.paystack_reference,
            "started_checkout": bool(p.checkout_url) or not p.reference,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "paid_at": p.paid_at.isoformat() if p.paid_at else None,
        }
        for p, name in (await db.execute(query)).all()
    ]


@router.post("/admin/payments/{payment_id}/recheck")
async def recheck_payment(payment_id: UUID, admin: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    """Ask Paystack about a pending payment and mark it paid if it went through (fixes a missed webhook)."""
    payment = await db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.status != "pending":
        raise HTTPException(status_code=400, detail="Only pending payments can be re-checked.")
    try:
        res = await verify_transaction(payment.paystack_reference)
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Couldn't reach Paystack. Try again shortly.")
    data = res.get("data") or {}
    paystack_status = data.get("status") or "unknown"
    audit(db, admin, "recheck_payment", "payment", payment.id, f"Paystack said: {paystack_status}")
    await db.commit()
    if paystack_status == "success":
        await confirm_payment(db, payment, int(data.get("amount") or 0), fee_from(data))
    return {"status": display_status(payment), "paystack_status": paystack_status}
