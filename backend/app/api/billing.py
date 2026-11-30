from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, update
from uuid import UUID
import json
import logging
from app.config import settings
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel

from app.database import get_db
from app.models.business import Business
from app.models.subscription import Subscription
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.paystack import initialize_transaction
from app.core.webhook_security import verify_paystack_signature
from app.core.plans import PLANS
from app.services.orders import confirm_payment

logger = logging.getLogger(__name__)

router = APIRouter()

TIERS = PLANS  # defined once in app/core/plans.py

class UpgradeRequest(BaseModel):
    plan: str

@router.get("/businesses/{business_id}/billing/status")
async def get_billing_status(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    biz_query = select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id)
    result = await db.execute(biz_query)
    business = result.scalar_one_or_none()
    
    if not business or business.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Business not found")
        
    tier = business.subscription.plan_tier if business.subscription else "free"
    status = business.subscription.status if business.subscription else "active"
    
    # Calculate usage
    now = datetime.now(timezone.utc)
    if business.subscription and business.subscription.current_period_start:
        period_start = business.subscription.current_period_start
    else:
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
    conv_query = select(func.count(Conversation.id)).where(
        Conversation.business_id == business_id,
        Conversation.created_at >= period_start
    )
    usage_result = await db.execute(conv_query)
    usage = usage_result.scalar() or 0
        
    return {
        "tier": tier,
        "status": status,
        "limit": business.conversation_limit,
        "usage": usage,
        "period_start": period_start.isoformat(),
        # When the paid month ends (no automatic renewal yet: roadmap Phase 13).
        "period_end": business.subscription.current_period_end.isoformat()
        if business.subscription and business.subscription.current_period_end
        else None,
        "available_tiers": TIERS
    }

@router.post("/businesses/{business_id}/billing/upgrade")
async def upgrade_plan(
    business_id: UUID,
    request: UpgradeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if request.plan not in TIERS:
        raise HTTPException(status_code=400, detail="Invalid plan")
        
    biz_query = select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id)
    result = await db.execute(biz_query)
    business = result.scalar_one_or_none()
    
    if not business or business.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Business not found")
        
    if request.plan == "free":
        if business.subscription:
            business.subscription.plan_tier = "free"
            business.subscription.status = "active"
            await db.commit()
        return {"status": "success", "message": "Downgraded to Free tier"}
        
    amount_kobo = TIERS[request.plan]["price_ngn"] * 100
    
    try:
        tx = await initialize_transaction(
            email=current_user.email,
            amount=amount_kobo,
            metadata={
                "business_id": str(business.id),
                "plan": request.plan,
                "type": "subscription_upgrade"
            },
            # Back to this business's Billing page, which waits for the webhook to confirm the upgrade.
            callback_url=f"{settings.FRONTEND_URL.rstrip('/')}/dashboard/businesses/{business.id}/billing?upgrade={request.plan}",
        )
        return {"authorization_url": tx["data"]["authorization_url"]}
    except Exception as e:
        logger.error(f"Error initializing Paystack transaction: {e}")
        raise HTTPException(status_code=500, detail="Failed to initialize payment")

@router.post("/webhooks/paystack")
async def paystack_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    # Verify the request really came from Paystack before trusting anything in it.
    # Without this, anyone could POST a fake "charge.success" and upgrade a business for free.
    raw_body = await request.body()
    if not verify_paystack_signature(
        raw_body,
        request.headers.get("x-paystack-signature"),
        settings.PAYSTACK_SECRET_KEY,
    ):
        logger.warning("Rejected Paystack webhook with a missing or invalid signature")
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = json.loads(raw_body)
    event = payload.get("event")
    
    if event == "charge.success":
        data = payload.get("data") or {}
        metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        if metadata.get("type") == "subscription_upgrade":
            business_id = metadata.get("business_id")
            new_plan = metadata.get("plan")

            # Defence in depth: the amount actually paid must cover the plan's price.
            if new_plan not in TIERS or data.get("amount", 0) < TIERS[new_plan]["price_ngn"] * 100:
                logger.warning(f"Ignoring subscription payment with unexpected plan/amount: {new_plan}, {data.get('amount')}")
                return {"status": "ignored"}
            
            biz_query = select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id)
            result = await db.execute(biz_query)
            business = result.scalar_one_or_none()
            
            if business:
                if not business.subscription:
                    business.subscription = Subscription(business_id=business.id)
                business.subscription.plan_tier = new_plan
                business.subscription.status = "active"
                
                now = datetime.now(timezone.utc)
                business.subscription.current_period_start = now
                business.subscription.current_period_end = now + timedelta(days=30)
                business.limit_notified_at = None

                # Resume the AI for conversations that were paused at the limit.
                await db.execute(
                    update(Conversation)
                    .where(Conversation.business_id == business.id, Conversation.status == "limit_reached")
                    .values(status="ai_handling")
                )

                await db.commit()
                logger.info(f"Business {business_id} successfully upgraded to {new_plan}")
        else:
            # A customer paying a business through an AI checkout link.
            await _record_customer_payment(db, data)

    return {"status": "ok"}


async def _record_customer_payment(db: AsyncSession, data: dict) -> None:
    reference = data.get("reference")
    if not reference:
        return
    result = await db.execute(select(Payment).where(Payment.paystack_reference == reference))
    payment = result.scalar_one_or_none()
    if payment is None:
        logger.warning(f"Paystack charge.success for unknown reference {reference}")
        return
    # Shared with the receipt page's check: whichever arrives first confirms it, once.
    await confirm_payment(db, payment, int(data.get("amount") or 0))
