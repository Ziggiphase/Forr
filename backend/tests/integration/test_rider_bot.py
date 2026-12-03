"""The Forr Riders bot: riders join through the owner's invite link and say when they're available."""
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.media import Media
from app.models.notification import Notification
from app.models.rider import Rider, RiderSignup
from app.models.user import User
from app.services import rider_bot

CHAT = 555001
RIDER_TG_ID = 777001


@pytest.fixture
def bot(monkeypatch):
    """A fake Telegram: records what the bot sends."""
    sent = []

    async def fake_call(method, payload=None, timeout=10.0):
        if method == "getMe":
            return {"username": "ForrRidersTestBot"}
        if method == "sendMessage":
            sent.append(payload)
        return {}

    async def fake_download(file_id):
        out = io.BytesIO()
        Image.new("RGB", (300, 300), (120, 80, 50)).save(out, "PNG")
        return out.getvalue()

    monkeypatch.setattr(rider_bot.settings, "RIDER_BOT_TOKEN", "123:test")
    monkeypatch.setattr(rider_bot, "call", fake_call)
    monkeypatch.setattr(rider_bot, "download_photo", fake_download)
    monkeypatch.setattr(rider_bot, "_username", None)
    return sent


def update(text=None, chat=CHAT, **extra) -> dict:
    message = {"chat": {"id": chat, "type": "private"}, "from": {"id": RIDER_TG_ID}, **extra}
    if text is not None:
        message["text"] = text
    return {"update_id": 1, "message": message}


async def say(*updates) -> None:
    for u in updates:
        async with async_session() as db:
            await rider_bot.handle_update(db, u)


async def _invite_code(business) -> str:
    async with async_session() as db:
        owner = await db.get(User, business.owner_id)
        owner.rider_invite_code = "invite-abc"
        await db.commit()
    return "invite-abc"


async def test_a_rider_joins_through_the_invite_link(business, bot):
    code = await _invite_code(business)
    await say(update(f"/start {code}"))
    assert "joining Ada's Bags" in bot[-1]["text"]

    await say(update("Tunde Bakare"))
    assert bot[-1]["reply_markup"]["keyboard"][0][0]["request_contact"] is True

    await say(update(contact={"phone_number": "2348030000000", "user_id": 999}))  # someone else's number
    assert "your own number" in bot[-1]["text"]
    await say(update(contact={"phone_number": "2348030000000", "user_id": RIDER_TG_ID}))
    await say(update("Motorbike"), update("lag-123-xy"))
    assert "photo of your face" in bot[-1]["text"]
    await say(update(photo=[{"file_id": "small", "file_size": 10}, {"file_id": "big", "file_size": 900}]))
    assert "You're set up as a rider for Ada's Bags" in bot[-1]["text"]
    assert bot[-1]["reply_markup"]["keyboard"][0][0]["text"] == rider_bot.GO_ONLINE

    async with async_session() as db:
        rider = (await db.execute(select(Rider))).scalar_one()
        assert (rider.name, rider.phone, rider.vehicle, rider.plate_number) == ("Tunde Bakare", "+2348030000000", "Motorbike", "LAG-123-XY")
        assert rider.telegram_chat_id == str(CHAT) and rider.status == "offline" and rider.photo_id
        assert (await db.get(Media, rider.photo_id)).kind == "rider"
        assert (await db.execute(select(RiderSignup))).scalars().all() == []
        notes = (await db.execute(select(Notification))).scalars().all()
        assert [n.title for n in notes] == ["A rider joined"]

    # Joining again just says so.
    await say(update(f"/start {code}"))
    assert "already a rider" in bot[-1]["text"]


async def test_going_online_and_offline(business, bot):
    code = await _invite_code(business)
    await say(update(f"/start {code}"), update("Ife"), update("0803 111 2222"), update("Car"), update(rider_bot.SKIP), update(rider_bot.SKIP))
    assert "You can send your photo" in bot[-1]["text"]

    await say(update(rider_bot.GO_ONLINE))
    assert "You're online for Ada's Bags" in bot[-1]["text"]
    async with async_session() as db:
        assert (await db.execute(select(Rider.status))).scalar_one() == "available"
    await say(update(rider_bot.GO_OFFLINE))
    async with async_session() as db:
        assert (await db.execute(select(Rider.status))).scalar_one() == "offline"
    await say(update("hello"))
    assert "You're offline" in bot[-1]["text"]


async def test_bad_answers_are_asked_again(business, bot):
    code = await _invite_code(business)
    await say(update(f"/start {code}"), update("X"))
    assert "full name" in bot[-1]["text"]
    await say(update("Ife Ade"), update("call me"))
    assert "doesn't look like a phone number" in bot[-1]["text"]
    await say(update("/cancel"))
    async with async_session() as db:
        assert (await db.execute(select(RiderSignup))).scalars().all() == []


async def test_strangers_and_old_links(business, bot):
    await say(update("hi"))
    assert "ask the shop" in bot[-1]["text"]
    await say(update("/start not-a-real-code"))
    assert "isn't working any more" in bot[-1]["text"]
    await say({"update_id": 2, "message": {"chat": {"id": -100, "type": "group"}, "text": "/start x"}})
    assert len(bot) == 2  # groups are ignored


async def test_a_rider_the_owner_added_is_linked_not_duplicated(business, bot):
    async with async_session() as db:
        db.add(Rider(owner_id=business.owner_id, name="Tunde", phone="0803 000 0000"))
        await db.commit()
    code = await _invite_code(business)
    await say(update(f"/start {code}"), update("Tunde Bakare"), update("+234 803 000 0000"), update("Motorbike"), update(rider_bot.SKIP), update(rider_bot.SKIP))
    async with async_session() as db:
        riders = (await db.execute(select(Rider))).scalars().all()
    assert len(riders) == 1 and riders[0].name == "Tunde Bakare" and riders[0].telegram_chat_id == str(CHAT)


async def test_owner_gets_an_invite_link_and_sees_rider_status(business, bot):
    code = await _invite_code(business)
    await say(update(f"/start {code}"), update("Ife"), update("0803 111 2222"), update("Car"), update(rider_bot.SKIP), update(rider_bot.SKIP), update(rider_bot.GO_ONLINE))
    async with async_session() as db:
        email = (await db.get(User, business.owner_id)).email
    await engine.dispose()
    owner = TestClient(app)
    owner.headers["Authorization"] = f"Bearer {create_access_token(email)}"

    assert owner.get("/api/v1/riders/invite").json()["link"] == "https://t.me/ForrRidersTestBot?start=invite-abc"
    new = owner.post("/api/v1/riders/invite/reset").json()["link"]
    assert new != "https://t.me/ForrRidersTestBot?start=invite-abc" and new.startswith("https://t.me/ForrRidersTestBot?start=")

    listed = owner.get("/api/v1/riders").json()
    assert listed[0]["status"] == "available" and listed[0]["telegram_connected"] is True

    # Removing the rider tells them in the bot.
    assert owner.delete(f"/api/v1/riders/{listed[0]['id']}").status_code == 204
    assert "removed you as a rider" in bot[-1]["text"]


async def test_the_webhook_needs_telegrams_secret(business, bot):
    client = TestClient(app)
    assert client.post("/api/v1/webhooks/rider-bot", json=update("hi")).status_code == 403
    ok = client.post("/api/v1/webhooks/rider-bot", json=update("hi"), headers={"X-Telegram-Bot-Api-Secret-Token": rider_bot.webhook_secret()})
    assert ok.status_code == 200 and "ask the shop" in bot[-1]["text"]
