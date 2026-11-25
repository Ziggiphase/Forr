import hashlib
import hmac
import json
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import async_session, engine
from app.main import app
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.services import agent as agent_module
from app.services.agent import generate_agent_response


def _post_paystack(payload: dict):
    body = json.dumps(payload).encode()
    sig = hmac.new(b"sk_test_forr_dummy", body, hashlib.sha512).hexdigest()
    return TestClient(app).post("/api/v1/webhooks/paystack", content=body, headers={"x-paystack-signature": sig})


async def _add_conversations(business, n, status="ai_handling"):
    async with async_session() as db:
        for i in range(n):
            db.add(Conversation(business_id=business.id, channel="telegram", customer_identifier=f"c{i}", status=status))
        await db.commit()


async def test_upgrade_resumes_paused_conversations(business):
    await _add_conversations(business, 3, status="limit_reached")
    async with async_session() as db:
        biz = await db.get(Business, business.id)
        biz.limit_notified_at = datetime.now(timezone.utc)
        await db.commit()
    await engine.dispose()  # TestClient runs on its own event loop

    res = _post_paystack({
        "event": "charge.success",
        "data": {"amount": 1_000_000, "reference": "sub-1",
                 "metadata": {"type": "subscription_upgrade", "business_id": str(business.id), "plan": "pro"}},
    })
    assert res.status_code == 200
    await engine.dispose()

    async with async_session() as db:
        statuses = (await db.execute(select(Conversation.status).where(Conversation.business_id == business.id))).scalars().all()
        biz = await db.get(Business, business.id)
    assert statuses == ["ai_handling"] * 3
    assert biz.limit_notified_at is None


async def test_underpaid_upgrade_is_ignored(business):
    await engine.dispose()
    _post_paystack({
        "event": "charge.success",
        "data": {"amount": 100, "metadata": {"type": "subscription_upgrade", "business_id": str(business.id), "plan": "premium"}},
    })
    await engine.dispose()
    async with async_session() as db:
        biz = await db.get(Business, business.id, populate_existing=True)
        await db.refresh(biz, ["subscription"])
    assert biz.subscription is None


async def test_customer_checkout_payment_is_marked_paid(business):
    async with async_session() as db:
        db.add(Payment(business_id=business.id, amount=1_500_000, status="pending", paystack_reference="ref-ok"))
        db.add(Payment(business_id=business.id, amount=1_500_000, status="pending", paystack_reference="ref-short"))
        await db.commit()
    await engine.dispose()

    for ref, amount in [("ref-ok", 1_500_000), ("ref-ok", 1_500_000), ("ref-short", 100)]:
        assert _post_paystack({"event": "charge.success", "data": {"reference": ref, "amount": amount,
                                                                   "metadata": {"type": "customer_checkout"}}}).status_code == 200
    await engine.dispose()

    async with async_session() as db:
        rows = dict((await db.execute(select(Payment.paystack_reference, Payment.status))).all())
    assert rows == {"ref-ok": "success", "ref-short": "pending"}


async def test_limit_email_is_sent_once_per_period(business, monkeypatch):
    sent = []

    async def fake_send_email(to, subject, body):
        sent.append(to)

    monkeypatch.setattr(agent_module, "send_email", fake_send_email)
    await _add_conversations(business, 50)  # Free tier limit

    for _ in range(3):
        reply, _, _, limit_reached, _ = await generate_agent_response(str(business.id), "hello")
        assert limit_reached

    assert len(sent) == 1
