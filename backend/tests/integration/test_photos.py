"""Product photos the agent sends, and photos customers send (which go to the owner)."""
import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.media import Media
from app.models.message import Message
from app.models.notification import Notification
from app.models.product import Product
from app.models.user import User
from app.services import agent as agent_module
from app.services import inbox, queue
from app.services.agent import generate_agent_response
from app.services.channels import parse_telegram_update, parse_twilio_form
from app.services.media import PhotoError, photo_marker, prepare_photo, split_photos, store_photo, without_photos


def png(width=2000, height=1000, mode="RGBA") -> bytes:
    out = io.BytesIO()
    Image.new(mode, (width, height), (200, 30, 30, 128) if mode == "RGBA" else (200, 30, 30)).save(out, "PNG")
    return out.getvalue()


# ---- Photo handling ------------------------------------------------------------------------

def test_photos_are_resized_and_saved_as_jpeg():
    data, width, height = prepare_photo(png())
    assert data[:3] == b"\xff\xd8\xff"  # JPEG
    assert (width, height) == (1280, 640)
    with pytest.raises(PhotoError):
        prepare_photo(b"not a picture")
    with pytest.raises(PhotoError):
        prepare_photo(b"")


def test_markers_round_trip():
    a, b = "0" * 8 + "-0000-0000-0000-" + "0" * 12, "1" * 8 + "-1111-1111-1111-" + "1" * 12
    assert split_photos(f"{photo_marker(a)} {photo_marker(b)} Red bag") == ([a, b], "Red bag")
    assert without_photos(f"{photo_marker(a)} is this yours?") == "(photo) is this yours?"


def test_incoming_photos_are_recognised():
    tg = parse_telegram_update({"update_id": 7, "message": {"chat": {"id": 5}, "caption": "this one", "photo": [{"file_id": "small"}, {"file_id": "big"}]}})
    assert (tg.photo_ref, tg.content) == ("big", "this one")
    no_caption = parse_telegram_update({"update_id": 8, "message": {"chat": {"id": 5}, "photo": [{"file_id": "big"}]}})
    assert (no_caption.photo_ref, no_caption.content) == ("big", "")
    assert parse_telegram_update({"update_id": 9, "message": {"chat": {"id": 5}, "sticker": {}}}) is None

    wa = parse_twilio_form({"From": "whatsapp:+234", "MessageSid": "SM1", "Body": "", "NumMedia": "1", "MediaContentType0": "image/jpeg", "MediaUrl0": "https://api.twilio.com/x"})
    assert (wa.photo_ref, wa.content) == ("https://api.twilio.com/x", "")
    voice = parse_twilio_form({"From": "whatsapp:+234", "MessageSid": "SM2", "Body": "", "MediaContentType0": "audio/ogg", "MediaUrl0": "https://api.twilio.com/y"})
    assert voice is None


# ---- The owner adds a photo ----------------------------------------------------------------

async def _product(business, with_photo=False):
    async with async_session() as db:
        product = Product(business_id=business.id, name="Red bag", price_kobo=1_500_000, quantity=3, category="Bags", status="active")
        if with_photo:
            product.photo_id = store_photo(db, business.id, "product", png(400, 400)).id
            await db.flush()
        db.add(product)
        await db.commit()
        return product.id, product.photo_id


async def _owner_client(business) -> TestClient:
    async with async_session() as db:
        email = (await db.get(User, business.owner_id)).email
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def test_owner_adds_replaces_and_removes_a_product_photo(business):
    product_id, _ = await _product(business)
    client = await _owner_client(business)
    base = f"/api/v1/businesses/{business.id}/products/{product_id}/photo"

    res = client.put(base, files={"file": ("bag.png", png(), "image/png")})
    assert res.status_code == 200, res.text
    first = res.json()["photo_id"]
    public = TestClient(app).get(f"/api/v1/media/{first}")  # no login: WhatsApp fetches it
    assert public.status_code == 200 and public.headers["content-type"] == "image/jpeg"

    second = client.put(base, files={"file": ("bag.jpg", png(300, 300, "RGB"), "image/png")}).json()["photo_id"]
    assert second != first
    assert TestClient(app).get(f"/api/v1/media/{first}").status_code == 404  # the old one is gone

    assert client.put(base, files={"file": ("notes.txt", b"hello", "text/plain")}).status_code == 400
    assert client.delete(base).json()["photo_id"] is None
    assert TestClient(app).get(f"/api/v1/media/{second}").status_code == 404


async def test_customer_photos_are_only_for_the_owner(business):
    async with async_session() as db:
        media_id = store_photo(db, business.id, "customer", png(200, 200)).id
        await db.commit()
    client = await _owner_client(business)
    assert TestClient(app).get(f"/api/v1/media/{media_id}").status_code == 404
    assert client.get(f"/api/v1/businesses/{business.id}/media/{media_id}").status_code == 200


# ---- The agent sends a photo ---------------------------------------------------------------

class FakeGroq:
    def __init__(self, message):
        self.message = message

    def __call__(self, *a, **k):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, headers=None, json=None, timeout=None):
        self.request = json
        message = self.message

        class Res:
            status_code = 200

            def json(self):
                return {"choices": [{"message": message}], "usage": {"total_tokens": 10, "prompt_tokens": 5, "completion_tokens": 5}}

        return Res()


async def test_the_agent_sends_a_products_photo_when_asked(business, monkeypatch):
    _, photo_id = await _product(business, with_photo=True)
    monkeypatch.setattr(agent_module.settings, "GROQ_API_KEY", "test-key")
    call = {"content": None, "tool_calls": [{"function": {"name": "send_product_photo", "arguments": json.dumps({"refs": ["P1", "P9"]})}}]}
    fake = FakeGroq(call)
    monkeypatch.setattr(agent_module.httpx, "AsyncClient", fake)

    reply, escalate, *_ = await generate_agent_response(business.id, "Send me a picture of the red bag")
    assert not escalate
    assert reply == f"{photo_marker(photo_id)} *Red bag* - NGN 15,000"
    assert "Photo: yes" in fake.request["messages"][0]["content"]
    assert "send_product_photo" in [t["function"]["name"] for t in fake.request["tools"]]


async def test_the_photo_tool_is_only_offered_when_a_product_has_a_photo(business, monkeypatch):
    await _product(business)
    monkeypatch.setattr(agent_module.settings, "GROQ_API_KEY", "test-key")
    fake = FakeGroq({"content": "Hi!"})
    monkeypatch.setattr(agent_module.httpx, "AsyncClient", fake)
    await generate_agent_response(business.id, "hello")
    assert "send_product_photo" not in [t["function"]["name"] for t in fake.request["tools"]]


async def test_a_photo_reply_is_sent_as_photos_and_made_up_photos_are_dropped(business, monkeypatch):
    _, photo_id = await _product(business, with_photo=True)
    async with async_session() as db:
        other = Business(owner_id=business.owner_id, name="Other", business_type="retail", integration_types=[], address="x", size="small", service_mode="both")
        db.add(other)
        await db.flush()
        foreign = store_photo(db, other.id, "product", png(50, 50)).id
        await db.commit()
    photos, texts = [], []

    async def fake_photo(biz, channel, to, data, media_id, caption=""):
        photos.append((str(media_id), caption))

    async def fake_text(biz, channel, to, text):
        texts.append(text)

    monkeypatch.setattr(queue, "send_photo", fake_photo)
    monkeypatch.setattr(queue, "send_text", fake_text)
    reply = f"{photo_marker(photo_id)} *Red bag* - ₦15,000\n{photo_marker(foreign)} *Not ours*\nWant one?"
    async with async_session() as db:
        biz = await db.get(Business, business.id)
        await queue.send_reply(db, biz, "telegram", "chat-1", reply)
    assert photos == [(str(photo_id), "*Red bag* - ₦15,000")]
    assert texts == ["*Not ours*\nWant one?"]


# ---- A customer sends a photo --------------------------------------------------------------

async def test_a_customer_photo_goes_to_the_owner(business, monkeypatch):
    async def fake_fetch(biz, channel, ref):
        assert ref == "file-1"
        return png(800, 600)

    async def no_ai(*a, **k):
        raise AssertionError("the AI must not answer photos")

    monkeypatch.setattr(inbox, "fetch_photo", fake_fetch)
    monkeypatch.setattr(inbox, "generate_agent_response", no_ai)
    reply = await inbox.process_incoming_message(business.id, "telegram", "chat-1", "Tunde", "do you have this?", photo_ref="file-1")
    assert reply == inbox.photo_holding("Ada's Bags")

    async with async_session() as db:
        conv = (await db.execute(select(Conversation))).scalar_one()
        assert conv.status == "needs_human"
        first = (await db.execute(select(Message).where(Message.sender_type == "customer"))).scalar_one()
        ids, caption = split_photos(first.content)
        assert caption == "do you have this?"
        media = await db.get(Media, ids[0])
        assert media.kind == "customer" and media.business_id == business.id
        assert (await db.execute(select(Notification))).scalar_one().title == "A customer sent a photo"


async def test_a_photo_that_cannot_be_downloaded_is_still_recorded(business, monkeypatch):
    from app.services.channels import ChannelError

    async def broken(*a):
        raise ChannelError("gone")

    monkeypatch.setattr(inbox, "fetch_photo", broken)
    await inbox.process_incoming_message(business.id, "whatsapp", "whatsapp:+234", None, "", photo_ref="https://api.twilio.com/x")
    async with async_session() as db:
        msg = (await db.execute(select(Message).where(Message.sender_type == "customer"))).scalar_one()
    assert "couldn't be loaded" in msg.content
