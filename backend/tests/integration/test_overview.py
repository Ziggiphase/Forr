"""The business overview summary (Overview page and business cards)."""
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.models.user import User


def _auth(email: str) -> dict:
    return {"Authorization": f"Bearer {create_access_token(email)}"}


async def _owner_email(business) -> str:
    async with async_session() as db:
        return (await db.get(User, business.owner_id)).email


async def test_overview_counts_this_period(business):
    now = datetime.now(timezone.utc)
    async with async_session() as db:
        db.add_all([
            Conversation(business_id=business.id, channel="telegram", customer_identifier="a", status="ai_handling", is_unread=True, last_activity_at=now),
            Conversation(business_id=business.id, channel="telegram", customer_identifier="b", status="needs_human", is_unread=True, last_activity_at=now),
            Conversation(business_id=business.id, channel="whatsapp", customer_identifier="c", status="ai_handling", is_unread=False, last_activity_at=now),
            Conversation(business_id=business.id, channel="whatsapp", customer_identifier="d", status="manual", is_unread=False, last_activity_at=now),
        ])
        db.add_all([
            Payment(business_id=business.id, amount=1_700_000, paystack_reference="ref-paid", status="success", paid_at=now),
            Payment(business_id=business.id, amount=500_000, paystack_reference="ref-pending", status="pending"),
        ])
        await db.commit()
    email = await _owner_email(business)
    await engine.dispose()

    res = TestClient(app).get(f"/api/v1/businesses/{business.id}/overview", headers=_auth(email))
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["stats"]["conversations"] == 4
    assert body["stats"]["unread"] == 2
    assert body["stats"]["needs_you"] == 1
    assert body["stats"]["escalation_rate"] == 0.5
    assert body["stats"]["orders_paid"] == 1
    assert body["stats"]["revenue_kobo"] == 1_700_000
    assert body["plan"] == {**body["plan"], "tier": "free", "usage": 4, "limit": 50, "limit_reached": False}
    assert body["business"]["agent_enabled"] is True
    assert len(body["recent_conversations"]) == 4
    assert {o["reference"] for o in body["recent_orders"]} == {"ref-paid", "ref-pending"}


async def test_overview_is_private(business):
    async with async_session() as db:
        db.add(User(name="Stranger", email="stranger@example.com", password_hash="x", is_active=True, is_email_verified=True))
        await db.commit()
    await engine.dispose()

    res = TestClient(app).get(f"/api/v1/businesses/{business.id}/overview", headers=_auth("stranger@example.com"))
    assert res.status_code == 404
