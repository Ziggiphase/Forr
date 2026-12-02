"""Orders, Analytics top products, Billing return address, Business settings and Account security."""
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api import billing as billing_api
from app.core.security import create_access_token, get_password_hash
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.user import User


async def _client(business, email=None) -> TestClient:
    async with async_session() as db:
        email = email or (await db.get(User, business.owner_id)).email
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def _add_orders(business):
    now = datetime.now(timezone.utc)
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="whatsapp", customer_identifier="whatsapp:+2348000000001", customer_name="Kemi")
        db.add(conv)
        await db.flush()
        db.add_all([
            Payment(
                business_id=business.id, conversation_id=conv.id, amount=2_100_000, paystack_reference="paid-1", status="success", paid_at=now,
                items=[{"product_id": "p1", "name": "Tote", "quantity": 2, "unit_price_kobo": 850_000}, {"product_id": "p2", "name": "Scarf", "quantity": 1, "unit_price_kobo": 400_000}],
            ),
            Payment(
                business_id=business.id, amount=850_000, paystack_reference="paid-2", status="success", paid_at=now,
                items=[{"product_id": "p1", "name": "Tote", "quantity": 1, "unit_price_kobo": 850_000}],
            ),
            Payment(business_id=business.id, amount=400_000, paystack_reference="pending-1", status="pending", customer_identifier="tg-55"),
        ])
        await db.commit()


async def test_orders_list_and_filter(business):
    await _add_orders(business)
    client = await _client(business)

    orders = client.get(f"/api/v1/businesses/{business.id}/orders").json()
    assert len(orders) == 3
    first_paid = next(o for o in orders if o["paystack_reference"] == "paid-1")
    assert first_paid["customer"] == "Kemi" and first_paid["conversation_id"]
    assert [i["name"] for i in first_paid["items"]] == ["Tote", "Scarf"]

    pending = client.get(f"/api/v1/businesses/{business.id}/orders", params={"status": "pending"}).json()
    assert [o["paystack_reference"] for o in pending] == ["pending-1"]
    assert client.get(f"/api/v1/businesses/{business.id}/orders", params={"status": "weird"}).status_code == 400


async def test_orders_are_private(business):
    async with async_session() as db:
        db.add(User(name="Stranger", email="stranger2@example.com", password_hash="x", is_active=True, is_email_verified=True))
        await db.commit()
    client = await _client(business, email="stranger2@example.com")
    assert client.get(f"/api/v1/businesses/{business.id}/orders").status_code == 404


async def test_analytics_top_products(business):
    await _add_orders(business)
    client = await _client(business)
    top = client.get(f"/api/v1/businesses/{business.id}/analytics", params={"days": 30}).json()["top_products"]
    assert top[0] == {"product_id": "p1", "name": "Tote", "quantity": 3, "revenue_kobo": 2_550_000}
    assert top[1]["name"] == "Scarf"


async def test_upgrade_sends_the_owner_back_to_billing(business, monkeypatch):
    seen = {}

    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None):
        seen["callback_url"] = callback_url
        return {"status": True, "data": {"authorization_url": "https://paystack.example/pay", "reference": "r1"}}

    monkeypatch.setattr(billing_api, "initialize_transaction", fake_init)
    client = await _client(business)
    res = client.post(f"/api/v1/businesses/{business.id}/billing/upgrade", json={"plan": "pro"})
    assert res.status_code == 200
    assert seen["callback_url"].endswith(f"/dashboard/businesses/{business.id}/billing?upgrade=pro")
    status = client.get(f"/api/v1/businesses/{business.id}/billing/status").json()
    assert "period_end" in status


async def test_business_details_can_be_edited(business):
    client = await _client(business)
    body = {"name": "  Ada's Bags & More ", "business_type": "Retail", "description": "", "address": "Ibadan", "size": "11-50", "service_mode": "both"}
    res = client.put(f"/api/v1/businesses/{business.id}", json=body)
    assert res.status_code == 200
    assert res.json()["name"] == "Ada's Bags & More"
    assert res.json()["description"] is None
    assert client.put(f"/api/v1/businesses/{business.id}", json={**body, "name": ""}).status_code == 422


async def test_password_change_needs_the_current_password(business):
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        owner.password_hash = get_password_hash("old-password-1")
        await db.commit()
    client = await _client(business)
    url = "/api/v1/users/me/password"
    assert client.post(url, json={"current_password": "wrong-password", "new_password": "new-password-2"}).status_code == 400
    assert client.post(url, json={"current_password": "old-password-1", "new_password": "short"}).status_code == 422
    assert client.post(url, json={"current_password": "old-password-1", "new_password": "new-password-2"}).status_code == 200


async def test_notifications_carry_their_link(business):
    async with async_session() as db:
        db.add(Notification(user_id=business.owner_id, title="AI paused", message="Limit reached", link=f"/dashboard/businesses/{business.id}/billing"))
        await db.commit()
    client = await _client(business)
    rows = client.get("/api/v1/notifications").json()
    assert rows[0]["link"] == f"/dashboard/businesses/{business.id}/billing"


async def test_bank_routes_are_not_mistaken_for_a_business_id(business, monkeypatch):
    from app.api import businesses as businesses_api

    async def banks():
        return [{"name": "Test Bank", "code": "001"}]

    async def resolve(number, code):
        return {"status": True, "data": {"account_name": "ADA OWNER"}}

    monkeypatch.setattr(businesses_api, "list_banks", banks)
    monkeypatch.setattr(businesses_api, "resolve_account_number", resolve)
    client = await _client(business)
    assert client.get("/api/v1/businesses/banks").json() == [{"name": "Test Bank", "code": "001"}]
    assert client.get("/api/v1/businesses/banks/resolve", params={"account_number": "0123456789", "bank_code": "001"}).json() == {"account_name": "ADA OWNER"}
    assert client.get("/api/v1/businesses/banks/resolve", params={"account_number": "123", "bank_code": "001"}).status_code == 400
    assert client.get(f"/api/v1/businesses/{business.id}/payout").json() == {"connected": False, "bank_name": None, "account_name": None, "account_last4": None}


async def test_profile_rename_and_password_change_without_a_usable_password(business):
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        owner.password_hash = "!unusable"  # e.g. an account created by an admin or a script
        await db.commit()
    client = await _client(business)
    assert client.put("/api/v1/users/me", json={"name": "New Name"}).json()["name"] == "New Name"
    res = client.post("/api/v1/users/me/password", json={"current_password": "guess-123", "new_password": "new-password-2"})
    assert res.status_code == 400


async def test_an_order_can_be_found_by_the_reference_the_customer_quotes(business):
    async with async_session() as db:
        db.add_all([
            Payment(business_id=business.id, amount=850_000, reference="forr_abcdefgh7k2Qx9ab", paystack_reference="forr_abcdefgh7k2Qx9ab-1a2b3c", status="success"),
            Payment(business_id=business.id, amount=400_000, reference="forr_zzzzzzzz_50%_off", paystack_reference="other-ref", status="pending"),
        ])
        await db.commit()
    client = await _client(business)
    base = f"/api/v1/businesses/{business.id}/orders"

    [order] = client.get(base, params={"reference": "7K2QX9AB"}).json()  # as printed in the chat: upper case
    assert order["order_reference"] == "7K2QX9AB" and order["paystack_reference"] == "forr_abcdefgh7k2Qx9ab-1a2b3c"
    assert [o["order_reference"] for o in client.get(base, params={"reference": "50%"}).json()] == ["_50%_OFF"]
    assert client.get(base, params={"reference": "%"}).json()[0]["order_reference"] == "_50%_OFF"  # % is literal, not "anything"

    found = client.get("/api/v1/search", params={"q": "7k2qx9ab"}).json()["orders"]
    assert [(o["order_reference"], o["business_id"]) for o in found] == [("7K2QX9AB", str(business.id))]
    assert client.get("/api/v1/search", params={"q": "7k2"}).json()["orders"] == []  # too short to search orders
