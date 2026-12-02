"""Admin area: admins only, audited actions, no message contents (Site Blueprint: Admin pages)."""
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api import admin as admin_api
from app.core.security import create_access_token, get_password_hash
from app.database import async_session, engine
from app.main import app
from app.models.audit_log import AuditLog
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.payment import Payment
from app.models.usage_event import UsageEvent
from app.models.user import User


async def _admin() -> User:
    async with async_session() as db:
        admin = User(name="Root", email="root@example.com", password_hash="x", role="admin", is_active=True, is_email_verified=True)
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        return admin


async def _client(email) -> TestClient:
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def _owner_email(business) -> str:
    async with async_session() as db:
        return (await db.get(User, business.owner_id)).email


async def test_owners_get_404_everywhere_in_admin(business):
    client = await _client(await _owner_email(business))
    for path in ("/api/v1/admin/stats", "/api/v1/admin/users", "/api/v1/admin/businesses", "/api/v1/admin/payments"):
        assert client.get(path).status_code == 404, path
    assert client.post(f"/api/v1/admin/businesses/{business.id}/agent-off", json={"reason": "abuse"}).status_code == 404


async def test_stats_users_and_businesses(business):
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="c1")
        db.add(conv)
        await db.flush()
        db.add(Message(conversation_id=conv.id, sender_type="customer", content="My card number is 1234", tokens_used=0))
        db.add(Message(conversation_id=conv.id, sender_type="ai", content="Thanks", tokens_used=120))
        db.add(UsageEvent(business_id=business.id, conversation_id=conv.id, feature="agent_reply", prompt_tokens=100, completion_tokens=20, total_tokens=120))
        db.add(Payment(business_id=business.id, amount=500_000, paystack_reference="r-1", status="success", paid_at=datetime.now(timezone.utc)))
        await db.commit()
    await _admin()
    client = await _client("root@example.com")

    stats = client.get("/api/v1/admin/stats").json()
    assert stats["users"] == 2 and stats["businesses"] == 1 and stats["businesses_by_plan"]["free"] == 1
    assert stats["conversations_this_month"] == 1 and stats["tokens_this_month"] == 120
    assert stats["payments_this_month"]["paid_kobo"] == 500_000

    users = client.get("/api/v1/admin/users", params={"q": "owner-"}).json()
    assert len(users) == 1 and users[0]["businesses"] == 1

    rows = client.get("/api/v1/admin/businesses").json()
    assert rows[0]["conversations_this_month"] == 1 and rows[0]["limit"] == 50 and rows[0]["tokens_used"] == 120
    detail = client.get(f"/api/v1/admin/businesses/{business.id}")
    assert detail.status_code == 200 and detail.json()["tokens_used"] == 120
    assert "1234" not in detail.text and "card number" not in detail.text  # never message contents


async def test_suspending_is_audited_and_blocks_the_owner(business):
    admin = await _admin()
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        owner.password_hash = get_password_hash("password-123")
        await db.commit()
        owner_email = owner.email
    client = await _client("root@example.com")

    assert client.post(f"/api/v1/admin/users/{business.owner_id}/suspend", json={"reason": ""}).status_code == 422
    assert client.post(f"/api/v1/admin/users/{business.owner_id}/suspend", json={"reason": "Fraud reports"}).status_code == 200
    assert client.post(f"/api/v1/admin/users/{admin.id}/suspend", json={"reason": "oops"}).status_code == 400

    login = TestClient(app).post("/api/v1/auth/login", data={"username": owner_email, "password": "password-123"})
    assert login.status_code == 403

    assert client.post(f"/api/v1/admin/businesses/{business.id}/agent-off", json={"reason": "Spam complaints"}).status_code == 200
    async with async_session() as db:
        logs = (await db.execute(select(AuditLog).order_by(AuditLog.created_at))).scalars().all()
        assert [(log.action, log.reason, log.actor_id) for log in logs] == [
            ("suspend_user", "Fraud reports", admin.id),
            ("agent_off", "Spam complaints", admin.id),
        ]
        assert (await db.get(Business, business.id)).agent_enabled is False


async def test_recheck_fixes_a_missed_webhook(business, monkeypatch):
    async with async_session() as db:
        p = Payment(business_id=business.id, amount=300_000, paystack_reference="ref-missed", status="pending")
        db.add(p)
        await db.commit()
        payment_id = p.id
    await _admin()

    async def paid(reference):
        assert reference == "ref-missed"
        return {"status": True, "data": {"status": "success", "amount": 300_000}}

    monkeypatch.setattr(admin_api, "verify_transaction", paid)
    client = await _client("root@example.com")
    assert client.get("/api/v1/admin/payments", params={"status": "pending"}).json()[0]["paystack_reference"] == "ref-missed"
    res = client.post(f"/api/v1/admin/payments/{payment_id}/recheck")
    assert res.json() == {"status": "success", "paystack_status": "success"}
    assert client.post(f"/api/v1/admin/payments/{payment_id}/recheck").status_code == 400  # no longer pending
