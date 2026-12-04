"""Automatic dispatch: paid delivery orders go to available riders in the Forr Riders bot."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.delivery_offer import DeliveryOffer
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.rider import Rider
from app.models.user import User
from app.services import dispatch, rider_bot
from app.services import orders as orders_service
from app.services.orders import create_order

ITEMS = [{"product_id": "p1", "name": "Red tote", "quantity": 1, "unit_price_kobo": 850_000}]


class FakeTelegram:
    def __init__(self):
        self.sent, self.edits, self.answers, self.next_id = [], [], [], 100

    async def call(self, method, payload=None, timeout=10.0):
        if method == "sendMessage":
            self.next_id += 1
            self.sent.append(payload)
            return {"message_id": self.next_id}
        if method == "editMessageText":
            self.edits.append(payload)
        if method == "answerCallbackQuery":
            self.answers.append(payload["text"])
        if method == "getMe":
            return {"username": "ForrRidersTestBot"}
        return {}

    def to(self, chat):
        return [m for m in self.sent if m["chat_id"] == chat]


@pytest.fixture
def tg(monkeypatch):
    fake = FakeTelegram()
    monkeypatch.setattr(rider_bot.settings, "RIDER_BOT_TOKEN", "123:test")
    monkeypatch.setattr(rider_bot, "call", fake.call)
    return fake


@pytest.fixture
def customer(monkeypatch):
    """Messages that went to the customer's chat."""
    out = []

    async def fake_send(business, channel, to, text):
        out.append(text)

    monkeypatch.setattr(orders_service.channels, "send_text", fake_send)
    return out


async def _rider(business, name, chat, status="available", last_job_minutes_ago=None) -> uuid.UUID:
    async with async_session() as db:
        r = Rider(owner_id=business.owner_id, name=name, phone=f"0803{chat}", telegram_chat_id=chat, status=status)
        if last_job_minutes_ago is not None:
            r.last_job_at = datetime.now(timezone.utc) - timedelta(minutes=last_job_minutes_ago)
        db.add(r)
        await db.commit()
        return r.id


async def _paid_order(business, fulfilment="delivery") -> uuid.UUID:
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="chat-1", customer_name="Kemi")
        db.add(conv)
        await db.flush()
        o = create_order(business.id, conv.id, "chat-1", 850_000, ITEMS)
        o.status, o.paid_at, o.fulfilment = "success", datetime.now(timezone.utc), fulfilment
        o.delivery_address, o.delivery_landmark, o.contact_phone = "5 Bode Thomas St, Surulere", "Near Total", "0803 999 0000"
        db.add(o)
        await db.commit()
        return o.id


async def offer(payment_id):
    async with async_session() as db:
        return await dispatch.offer_next(db, await db.get(Payment, payment_id))


async def tap(chat, data):
    async with async_session() as db:
        await rider_bot.handle_update(db, {"update_id": 1, "callback_query": {"id": "cb", "data": data, "message": {"chat": {"id": int(chat)}}}})


async def pending_offer(payment_id) -> DeliveryOffer | None:
    async with async_session() as db:
        return (await db.execute(select(DeliveryOffer).where(DeliveryOffer.payment_id == payment_id, DeliveryOffer.status == "pending"))).scalar_one_or_none()


async def test_the_longest_waiting_available_rider_is_offered_the_job(business, tg, customer):
    await _rider(business, "Recent", "11", last_job_minutes_ago=5)
    await _rider(business, "Waited", "12", last_job_minutes_ago=90)
    await _rider(business, "Off", "13", status="offline")
    async with async_session() as db:
        db.add(Rider(owner_id=business.owner_id, name="Manual", phone="0803 000 1111"))  # not on Telegram
        await db.commit()
    payment_id = await _paid_order(business)

    made = await offer(payment_id)
    assert made is not None
    [msg] = tg.sent
    assert msg["chat_id"] == "12"
    assert "5 Bode Thomas St" in msg["text"] and "Red tote" in msg["text"] and "google.com/maps" in msg["text"]
    assert "0803 999 0000" not in msg["text"]  # the customer's number only after accepting
    assert [b["callback_data"] for b in msg["reply_markup"]["inline_keyboard"][0]] == [f"acc:{made.id}", f"dec:{made.id}"]
    assert await offer(payment_id) is None  # one offer at a time


async def test_accept_pick_up_and_deliver(business, tg, customer):
    await _rider(business, "Tunde", "21")
    payment_id = await _paid_order(business)
    made = await offer(payment_id)

    await tap("21", f"acc:{made.id}")
    assert tg.answers[-1] == "Job accepted"
    assert "0803 999 0000" in tg.edits[-1]["text"] and "Kemi" in tg.edits[-1]["text"]
    assert "Your rider is Tunde" in customer[-1] and "/rider" in customer[-1]

    await tap("21", f"pick:{made.id}")
    assert "on its way with Tunde" in customer[-1]
    await tap("21", f"done:{made.id}")
    assert "marked as delivered" in customer[-1]
    assert tg.edits[-1]["text"].startswith("✅ Delivered")

    async with async_session() as db:
        p = await db.get(Payment, payment_id)
        rider = (await db.execute(select(Rider))).scalar_one()
    assert p.delivery_status == "delivered" and p.rider["name"] == "Tunde" and rider.last_job_at is not None
    await tap("21", f"done:{made.id}")
    assert tg.answers[-1] == "Already done."


async def test_decline_goes_to_the_next_rider_then_the_order_waits(business, tg, customer):
    await _rider(business, "A", "31", last_job_minutes_ago=60)
    await _rider(business, "B", "32", last_job_minutes_ago=10)
    payment_id = await _paid_order(business)
    first = await offer(payment_id)
    await tap("31", f"dec:{first.id}")
    second = await pending_offer(payment_id)
    assert tg.sent[-1]["chat_id"] == "32"
    await tap("32", f"dec:{second.id}")
    assert await pending_offer(payment_id) is None

    async with async_session() as db:
        p = await db.get(Payment, payment_id)
        notes = (await db.execute(select(Notification))).scalars().all()
    assert p.awaiting_rider_since is not None
    assert [n.title for n in notes] == ["An order is waiting for a rider"]
    await offer(payment_id)  # asked again: no second notification
    async with async_session() as db:
        assert len((await db.execute(select(Notification))).scalars().all()) == 1


async def test_unanswered_offers_move_on_and_twice_sets_the_rider_offline(business, tg, customer):
    sleepy = await _rider(business, "Sleepy", "41", last_job_minutes_ago=600)
    await _rider(business, "Awake", "42", last_job_minutes_ago=1)
    one, two = await _paid_order(business), await _paid_order(business)
    await offer(one)
    assert tg.sent[-1]["chat_id"] == "41"

    async def expire_all():
        async with async_session() as db:
            await db.execute(update(DeliveryOffer).where(DeliveryOffer.status == "pending").values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
            await db.commit()
            await dispatch.expire_offers(db)

    await expire_all()
    assert tg.sent[-1]["chat_id"] == "42"  # order one moved on
    assert "wasn't accepted in time" in tg.edits[-1]["text"]

    await offer(two)  # Awake is busy with an offer, so Sleepy again
    assert tg.sent[-1]["chat_id"] == "41"
    await expire_all()
    async with async_session() as db:
        r = await db.get(Rider, sleepy)
    assert r.status == "offline"
    assert any("set offline" in m["text"] for m in tg.to("41"))


async def test_a_rider_coming_online_gets_the_waiting_order(business, tg, customer):
    await _rider(business, "Late", "51", status="offline")
    payment_id = await _paid_order(business)
    assert await offer(payment_id) is None
    async with async_session() as db:
        await rider_bot.handle_update(db, {"update_id": 1, "message": {"chat": {"id": 51, "type": "private"}, "from": {"id": 9}, "text": rider_bot.GO_ONLINE}})
    assert (await pending_offer(payment_id)) is not None
    assert tg.sent[-1]["chat_id"] == "51" and "New delivery" in tg.sent[-1]["text"]


async def test_going_offline_passes_the_offer_on(business, tg, customer):
    await _rider(business, "A", "61", last_job_minutes_ago=60)
    await _rider(business, "B", "62", last_job_minutes_ago=1)
    payment_id = await _paid_order(business)
    await offer(payment_id)
    async with async_session() as db:
        await rider_bot.handle_update(db, {"update_id": 1, "message": {"chat": {"id": 61, "type": "private"}, "from": {"id": 9}, "text": rider_bot.GO_OFFLINE}})
    assert tg.sent[-1]["chat_id"] == "62"


async def test_the_owner_can_still_assign_by_hand(business, tg, customer):
    await _rider(business, "Bot rider", "71")
    async with async_session() as db:
        manual = Rider(owner_id=business.owner_id, name="Manual", phone="0803 000 2222")
        db.add(manual)
        await db.commit()
        manual_id, email = manual.id, (await db.get(User, business.owner_id)).email
    payment_id = await _paid_order(business)
    made = await offer(payment_id)
    await engine.dispose()
    owner = TestClient(app)
    owner.headers["Authorization"] = f"Bearer {create_access_token(email)}"

    listed = owner.get(f"/api/v1/businesses/{business.id}/orders").json()[0]
    assert listed["offered_to"] == "Bot rider" and listed["offer_expires_at"]
    res = owner.post(f"/api/v1/businesses/{business.id}/orders/{payment_id}/delivery", json={"status": "preparing", "rider_id": str(manual_id)})
    assert res.status_code == 200
    assert "given to another rider by the shop" in tg.edits[-1]["text"]
    await tap("71", f"acc:{made.id}")
    assert tg.answers[-1] == "Sorry, this offer has closed."


async def test_nothing_is_offered_when_auto_assign_is_off_or_for_pickup(business, tg, customer):
    await _rider(business, "Tunde", "81")
    pickup = await _paid_order(business, fulfilment="pickup")
    assert await offer(pickup) is None
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        owner.auto_dispatch, email = False, owner.email
        await db.commit()
    payment_id = await _paid_order(business)
    assert await offer(payment_id) is None and tg.sent == []

    # Turning it on sends out orders already waiting.
    await engine.dispose()
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    res = client.put("/api/v1/riders/settings", json={"auto_dispatch": True})
    assert res.json() == {"auto_dispatch": True, "bot_ready": True}
    assert len(tg.sent) == 1 and tg.sent[0]["chat_id"] == "81"


async def test_paying_offers_the_order(business, tg, customer):
    await _rider(business, "Tunde", "91")
    async with async_session() as db:
        o = create_order(business.id, None, "chat-1", 850_000, ITEMS)
        o.fulfilment, o.delivery_address = "delivery", "5 Bode Thomas St"
        db.add(o)
        await db.commit()
        assert await orders_service.confirm_payment(db, o, 850_000) is True
    assert tg.sent[-1]["chat_id"] == "91"


async def test_only_the_offered_rider_can_tap(business, tg, customer):
    await _rider(business, "Tunde", "95")
    payment_id = await _paid_order(business)
    made = await offer(payment_id)
    await tap("96", f"acc:{made.id}")
    assert tg.answers[-1] == "This job isn't available."
    await tap("95", "acc:not-a-uuid")
    assert tg.answers[-1] == "This job isn't available."
