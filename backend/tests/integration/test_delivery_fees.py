"""Delivery fees by area: the owner's list, checkout charging it, and the agent quoting it."""
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api import pay as pay_api
from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.business import Business
from app.models.payment import Payment
from app.models.user import User
from app.services.agent import build_agent_payload
from app.services.orders import create_order

ITEMS = [{"product_id": "p1", "name": "Tote", "quantity": 2, "unit_price_kobo": 850_000}]  # ₦17,000
ADDRESS = {"address": "5 Bode Thomas St, Surulere", "phone": "0803 111 2222"}
PRICING = {
    "zones": [{"name": "Yaba, Surulere", "fee_kobo": 150_000}, {"name": "Lekki", "fee_kobo": 350_000}],
    "elsewhere_kobo": None,
    "free_over_kobo": None,
}


async def _owner_client(business) -> TestClient:
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        email = owner.email
    await engine.dispose()
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def _order(business) -> str:
    async with async_session() as db:
        order = create_order(business.id, None, "chat-1", 1_700_000, ITEMS)
        db.add(order)
        await db.commit()
        reference = order.reference
    await engine.dispose()
    return reference


async def _payment(reference) -> Payment:
    async with async_session() as db:
        payment = (await db.execute(select(Payment).where(Payment.reference == reference))).scalar_one()
    await engine.dispose()
    return payment


def _fake_paystack(monkeypatch) -> list:
    calls = []

    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None, reference=None):
        calls.append(amount)
        return {"status": True, "data": {"authorization_url": f"https://paystack.example/{reference}", "reference": reference}}

    monkeypatch.setattr(pay_api, "initialize_transaction", fake_init)
    return calls


async def _set_pricing(business, pricing) -> dict:
    client = await _owner_client(business)
    res = client.put(f"/api/v1/businesses/{business.id}/delivery-pricing", json=pricing)
    assert res.status_code == 200, res.text
    return res.json()["delivery_pricing"]


async def test_owner_saves_fees_and_areas_get_ids_that_stay(business):
    saved = await _set_pricing(business, PRICING)
    ids = [z["id"] for z in saved["zones"]]
    assert all(ids) and len(set(ids)) == 2
    # Editing a fee keeps the area's id, so a customer's chosen area still means the same place.
    saved["zones"][0]["fee_kobo"] = 200_000
    again = await _set_pricing(business, saved)
    assert [z["id"] for z in again["zones"]] == ids and again["zones"][0]["fee_kobo"] == 200_000
    # An empty list turns fees off.
    assert await _set_pricing(business, {"zones": [], "elsewhere_kobo": None, "free_over_kobo": 5_000_000}) is None


async def test_fee_list_is_checked(business):
    client = await _owner_client(business)
    url = f"/api/v1/businesses/{business.id}/delivery-pricing"
    twice = {"zones": [{"name": "Yaba", "fee_kobo": 1}, {"name": " yaba ", "fee_kobo": 2}]}
    assert client.put(url, json=twice).status_code == 422
    assert client.put(url, json={"zones": [{"name": "Yaba", "fee_kobo": -5}]}).status_code == 422
    assert client.put(url, json={"zones": [{"name": "", "fee_kobo": 100}]}).status_code == 422
    assert TestClient(app).put(url, json=PRICING).status_code == 401


async def test_checkout_adds_the_area_fee_and_a_new_area_opens_a_new_payment(business, monkeypatch):
    calls = _fake_paystack(monkeypatch)
    zones = (await _set_pricing(business, PRICING))["zones"]
    ref = await _order(business)
    client = TestClient(app)

    summary = client.get(f"/api/v1/pay/{ref}").json()
    assert summary["items_kobo"] == 1_700_000 and len(summary["delivery_pricing"]["zones"]) == 2

    start = {"email": "kemi@example.com", "fulfilment": "delivery", **ADDRESS}
    assert client.post(f"/api/v1/pay/{ref}/start", json=start).json()["detail"] == "Choose your delivery area."
    assert client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": "elsewhere"}).status_code == 400  # not offered
    first = client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": zones[0]["id"]}).json()
    assert calls == [1_850_000]
    # Same area again: the open payment is reused.
    assert client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": zones[0]["id"]}).json() == first
    # Another area changes the total, so Paystack needs a new payment.
    client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": zones[1]["id"]})
    assert calls == [1_850_000, 2_050_000]
    payment = await _payment(ref)
    assert (payment.items_kobo, payment.delivery_fee_kobo, payment.delivery_area, payment.amount) == (1_700_000, 350_000, "Lekki", 2_050_000)

    # Pickup has no fee.
    client.post(f"/api/v1/pay/{ref}/start", json={"email": "kemi@example.com", "fulfilment": "pickup", "phone": "0803 111 2222"})
    assert calls[-1] == 1_700_000
    payment = await _payment(ref)
    assert (payment.delivery_fee_kobo, payment.delivery_area) == (0, None)


async def test_anywhere_else_and_free_delivery(business, monkeypatch):
    calls = _fake_paystack(monkeypatch)
    zones = (await _set_pricing(business, {**PRICING, "elsewhere_kobo": 500_000, "free_over_kobo": 2_000_000}))["zones"]
    ref = await _order(business)  # ₦17,000 of items: under the ₦20,000 free-delivery amount
    client = TestClient(app)
    start = {"email": "kemi@example.com", "fulfilment": "delivery", **ADDRESS}
    client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": "elsewhere"})
    assert calls == [2_200_000]
    assert (await _payment(ref)).delivery_area == "Somewhere else"

    await _set_pricing(business, {"zones": zones, "elsewhere_kobo": 500_000, "free_over_kobo": 1_700_000})
    client.post(f"/api/v1/pay/{ref}/start", json={**start, "area": zones[1]["id"]})
    assert calls[-1] == 1_700_000  # items cost the free-delivery amount: delivery is free
    payment = await _payment(ref)
    assert (payment.delivery_fee_kobo, payment.delivery_area) == (0, "Lekki")


async def test_no_fees_set_means_no_fee(business, monkeypatch):
    calls = _fake_paystack(monkeypatch)
    ref = await _order(business)
    client = TestClient(app)
    assert client.get(f"/api/v1/pay/{ref}").json()["delivery_pricing"] is None
    client.post(f"/api/v1/pay/{ref}/start", json={"email": "kemi@example.com", "fulfilment": "delivery", **ADDRESS})
    assert calls == [1_700_000]
    assert (await _payment(ref)).delivery_fee_kobo is None


async def test_agent_quotes_the_same_fees(business):
    await _set_pricing(business, {**PRICING, "free_over_kobo": 5_000_000})
    async with async_session() as db:
        biz = await db.get(Business, business.id)
    prompt = build_agent_payload(biz, [], [], "how much is delivery to lekki?")["messages"][0]["content"]
    assert "Lekki: NGN 3,500" in prompt and "Yaba, Surulere: NGN 1,500" in prompt
    assert "Free delivery when the items cost NGN 50,000 or more" in prompt
    assert "Other areas: not delivered to" in prompt
