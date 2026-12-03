"""Customer checkout through Forr links: summary, starting payment, and confirming it once."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api import pay as pay_api
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.payment import Payment
from app.services import orders as orders_service
from app.services.orders import create_order

ITEMS = [{"product_id": "p1", "name": "Tote", "quantity": 2, "unit_price_kobo": 850_000}]
DELIVERY = {"fulfilment": "delivery", "address": "5 Bode Thomas St, Surulere", "landmark": "Near Total filling station", "phone": "0803 111 2222"}


def start(email: str, **details) -> dict:
    return {"email": email, **DELIVERY, **details}


async def _order(business, created_at=None) -> str:
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="chat-777", customer_name="Kemi")
        db.add(conv)
        await db.flush()
        order = create_order(business.id, conv.id, "chat-777", 1_700_000, ITEMS)
        if created_at:
            order.created_at = created_at
        db.add(order)
        await db.commit()
        reference = order.reference
    await engine.dispose()  # TestClient runs on its own event loop
    return reference


async def test_summary_shows_the_order_but_not_the_customer(business):
    ref = await _order(business)
    res = TestClient(app).get(f"/api/v1/pay/{ref}")
    assert res.status_code == 200
    body = res.json()
    assert body["business_name"] == "Ada's Bags"
    assert body["amount_kobo"] == 1_700_000 and body["items"] == ITEMS and body["status"] == "pending"
    assert "chat-777" not in res.text and "Kemi" not in res.text
    assert TestClient(app).get("/api/v1/pay/forr_does-not-exist").status_code == 404


async def test_links_are_long_and_random(business):
    a, b = await _order(business), await _order(business)
    assert a != b and len(a) >= 20


async def test_start_reuses_the_open_payment_and_uses_the_stored_price(business, monkeypatch):
    calls = []

    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None, reference=None):
        calls.append({"email": email, "amount": amount, "callback_url": callback_url, "reference": reference})
        return {"status": True, "data": {"authorization_url": f"https://paystack.example/{reference}", "reference": reference}}

    monkeypatch.setattr(pay_api, "initialize_transaction", fake_init)
    ref = await _order(business)
    client = TestClient(app)

    first = client.post(f"/api/v1/pay/{ref}/start", json=start("Kemi@Example.com")).json()
    again = client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com")).json()
    assert first == again and len(calls) == 1
    assert calls[0]["amount"] == 1_700_000  # from the database, not the request
    assert calls[0]["callback_url"].endswith(f"/pay/{ref}/done")
    assert calls[0]["reference"].startswith(ref + "-")
    assert client.post(f"/api/v1/pay/{ref}/start", json=start("not-an-email")).status_code == 422


async def test_expired_links_cannot_be_paid(business):
    ref = await _order(business, created_at=datetime.now(timezone.utc) - timedelta(days=2))
    client = TestClient(app)
    assert client.get(f"/api/v1/pay/{ref}").json()["status"] == "expired"
    assert client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com")).status_code == 410


async def test_receipt_confirms_with_paystack_once_and_tells_the_customer(business, monkeypatch):
    told = []

    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None, reference=None):
        return {"status": True, "data": {"authorization_url": "https://paystack.example/x", "reference": reference}}

    async def fake_verify(reference):
        return {"status": True, "data": {"status": "success", "amount": 1_700_000, "fees": 26_000}}

    async def fake_tell(db, payment):
        told.append(payment.reference)

    monkeypatch.setattr(pay_api, "initialize_transaction", fake_init)
    monkeypatch.setattr(orders_service, "verify_transaction", fake_verify)
    monkeypatch.setattr(orders_service, "tell_customer_paid", fake_tell)
    ref = await _order(business)
    client = TestClient(app)

    # Before the customer has started paying there is nothing to verify.
    assert client.get(f"/api/v1/pay/{ref}/status").json()["status"] == "pending"
    client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com"))
    assert client.get(f"/api/v1/pay/{ref}/status").json()["status"] == "success"
    assert client.get(f"/api/v1/pay/{ref}/status").json()["status"] == "success"
    assert told == [ref]  # once, however often the receipt checks
    assert client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com")).status_code == 409


async def test_underpaid_or_failed_attempts_are_not_marked_paid(business, monkeypatch):
    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None, reference=None):
        return {"status": True, "data": {"authorization_url": "https://paystack.example/x", "reference": reference}}

    async def failed(reference):
        return {"status": True, "data": {"status": "failed", "amount": 0}}

    monkeypatch.setattr(pay_api, "initialize_transaction", fake_init)
    monkeypatch.setattr(orders_service, "verify_transaction", failed)
    ref = await _order(business)
    client = TestClient(app)
    client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com"))
    assert client.get(f"/api/v1/pay/{ref}/status").json()["status"] == "failed"

    async with async_session() as db:
        payment = (await db.execute(select(Payment).where(Payment.reference == ref))).scalar_one()
        assert payment.status == "pending" and payment.checkout_url is None  # ready for a new attempt
        assert await orders_service.confirm_payment(db, payment, 100) is False  # underpaid


async def test_the_worker_recheck_confirms_a_payment_whose_webhook_never_came(business, monkeypatch):
    """The customer paid but never got back to the receipt page, and Paystack's webhook was missed."""
    told, asked = [], []

    async def fake_verify(reference):
        asked.append(reference)
        return {"status": True, "data": {"status": "success", "amount": 1_700_000, "fees": 26_000}}

    async def fake_tell(db, payment):
        told.append(payment.reference)

    monkeypatch.setattr(orders_service, "verify_transaction", fake_verify)
    monkeypatch.setattr(orders_service, "tell_customer_paid", fake_tell)
    started = await _order(business)
    not_started = await _order(business)
    too_old = await _order(business, created_at=datetime.now(timezone.utc) - timedelta(days=3))
    async with async_session() as db:
        for payment in (await db.execute(select(Payment))).scalars():
            if payment.reference in (started, too_old):
                payment.checkout_url = "https://paystack.example/x"
                payment.paystack_reference = f"{payment.reference}-a1"
        await db.commit()

    assert await orders_service.recheck_open_payments() == 1
    assert asked == [f"{started}-a1"]  # never asks about orders nobody started paying, or old ones
    assert told == [started]
    assert await orders_service.recheck_open_payments() == 0  # already paid: not asked again
    async with async_session() as db:
        statuses = {p.reference: p.status for p in (await db.execute(select(Payment))).scalars()}
    assert statuses == {started: "success", not_started: "pending", too_old: "pending"}
    async with async_session() as db:
        fees = {p.reference: p.fee_kobo for p in (await db.execute(select(Payment))).scalars()}
    assert fees == {started: 26_000, not_started: None, too_old: None}  # what Paystack said it charged


async def test_paying_takes_the_items_out_of_stock_exactly_once(business, monkeypatch):
    import asyncio

    from app.models.product import Product

    async def fake_tell(db, payment):
        pass

    monkeypatch.setattr(orders_service, "tell_customer_paid", fake_tell)
    async with async_session() as db:
        tote = Product(business_id=business.id, name="Tote", price_kobo=850_000, quantity=5, category="Bags", status="active")
        scarf = Product(business_id=business.id, name="Scarf", price_kobo=400_000, quantity=1, category="Wear", status="active")
        db.add_all([tote, scarf])
        await db.flush()
        items = [
            {"product_id": str(tote.id), "name": "Tote", "quantity": 2, "unit_price_kobo": 850_000},
            # More than is left (stock changed after the link was sent): stock stops at 0.
            {"product_id": str(scarf.id), "name": "Scarf", "quantity": 3, "unit_price_kobo": 400_000},
            {"product_id": "not-a-uuid", "name": "Old item", "quantity": 1, "unit_price_kobo": 100},
        ]
        order = create_order(business.id, None, "chat-1", 2_900_100, items)
        db.add(order)
        await db.commit()
        order_id, tote_id, scarf_id = order.id, tote.id, scarf.id

    async def confirm_in_own_session():
        async with async_session() as db:
            payment = await db.get(Payment, order_id)
            return await orders_service.confirm_payment(db, payment, 2_900_100)

    # The webhook and the receipt page arriving at the same moment.
    results = await asyncio.gather(confirm_in_own_session(), confirm_in_own_session())
    assert sorted(results) == [False, True]
    assert await confirm_in_own_session() is False  # and again later

    async with async_session() as db:
        assert (await db.get(Product, tote_id)).quantity == 3
        assert (await db.get(Product, scarf_id)).quantity == 0
        paid = await db.get(Payment, order_id)
        assert paid.status == "success"
        assert paid.fee_kobo == 53_501  # Paystack didn't say, so estimated: 1.5% of N29,001 + N100


async def test_checkout_saves_delivery_details_for_the_owner_only(business, monkeypatch):
    async def fake_init(email, amount, metadata, subaccount=None, callback_url=None, reference=None):
        return {"status": True, "data": {"authorization_url": "https://paystack.example/x", "reference": reference}}

    monkeypatch.setattr(pay_api, "initialize_transaction", fake_init)
    ref = await _order(business)
    client = TestClient(app)
    url = f"/api/v1/pay/{ref}/start"

    # Delivery needs a real address and a phone number the rider can call.
    assert client.post(url, json=start("kemi@example.com", address="Lagos")).status_code == 422
    assert client.post(url, json=start("kemi@example.com", address=None)).status_code == 422
    assert client.post(url, json=start("kemi@example.com", phone="call me")).status_code == 422
    assert client.post(url, json={"email": "kemi@example.com"}).status_code == 422
    assert client.post(url, json=start("kemi@example.com", note="  Call   when you   arrive ")).status_code == 200

    async with async_session() as db:
        p = (await db.execute(select(Payment).where(Payment.reference == ref))).scalar_one()
        assert (p.fulfilment, p.delivery_address, p.delivery_landmark) == ("delivery", DELIVERY["address"], DELIVERY["landmark"])
        assert p.contact_phone == "0803 111 2222" and p.delivery_note == "Call when you arrive"
    await engine.dispose()

    # The customer's page shows where it's going, but never the phone number.
    page = client.get(f"/api/v1/pay/{ref}")
    assert page.json()["delivery_address"] == DELIVERY["address"] and page.json()["offers_pickup"] is True
    assert "0803 111 2222" not in page.text

    # Changing to pickup before paying replaces the address; the shop's address is shown instead.
    assert client.post(url, json=start("kemi@example.com", fulfilment="pickup", address=None)).status_code == 200
    page = client.get(f"/api/v1/pay/{ref}").json()
    assert page["fulfilment"] == "pickup" and page["delivery_address"] is None and page["pickup_address"] == business.address


async def test_online_only_shops_do_not_offer_pickup(business, monkeypatch):
    async with async_session() as db:
        biz = await db.get(type(business), business.id)
        biz.service_mode = "online-remote-only"
        await db.commit()
    ref = await _order(business)
    client = TestClient(app)
    assert client.get(f"/api/v1/pay/{ref}").json()["offers_pickup"] is False
    res = client.post(f"/api/v1/pay/{ref}/start", json=start("kemi@example.com", fulfilment="pickup", address=None))
    assert res.status_code == 400 and "only delivers" in res.json()["detail"]


async def test_the_payment_message_says_what_happens_next(business, monkeypatch):
    sent = []

    async def fake_send(biz, channel, to, text):
        sent.append(text)

    monkeypatch.setattr(orders_service.channels, "send_text", fake_send)
    ref = await _order(business)
    async with async_session() as db:
        p = (await db.execute(select(Payment).where(Payment.reference == ref))).scalar_one()
        p.fulfilment = "pickup"
        await orders_service.tell_customer_paid(db, p)
        p.fulfilment = "delivery"
        await orders_service.tell_customer_paid(db, p)
    assert f"pick it up at {business.address}" in sent[0]
    assert "when a rider is on the way" in sent[1]
