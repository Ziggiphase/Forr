"""Webhook routes must reject requests that aren't really from Paystack / Twilio."""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.core.encryption import encrypt_token
from app.core.webhook_security import compute_twilio_signature
from app.database import get_db
from app.main import app

# TestClient without a `with` block skips the app's startup, so no database or
# Telegram poller is needed for these tests.
client = TestClient(app)


def _sign_paystack(body: bytes) -> str:
    return hmac.new(b"sk_test_forr_dummy", body, hashlib.sha512).hexdigest()


def test_paystack_webhook_rejects_unsigned_request():
    body = json.dumps({"event": "charge.success", "data": {"metadata": {"type": "subscription_upgrade"}}})
    res = client.post("/api/v1/webhooks/paystack", content=body, headers={"content-type": "application/json"})
    assert res.status_code == 401


def test_paystack_webhook_rejects_wrong_signature():
    body = json.dumps({"event": "charge.success"}).encode()
    res = client.post("/api/v1/webhooks/paystack", content=body, headers={"x-paystack-signature": "0" * 128})
    assert res.status_code == 401


def test_paystack_webhook_accepts_signed_request():
    body = json.dumps({"event": "transfer.success", "data": {}}).encode()
    res = client.post("/api/v1/webhooks/paystack", content=body, headers={"x-paystack-signature": _sign_paystack(body)})
    assert res.status_code == 200


AUTH_TOKEN = "twilio-auth-token-for-tests"
BUSINESS_ID = "11111111-1111-1111-1111-111111111111"
WEBHOOK_PATH = f"/api/v1/webhooks/twilio/whatsapp/{BUSINESS_ID}"


class _FakeResult:
    def __init__(self, obj):
        self._obj = obj

    def scalar_one_or_none(self):
        return self._obj


class _FakeSession:
    def __init__(self, business):
        self.business = business

    async def execute(self, _query):
        return _FakeResult(self.business)

    async def get(self, _model, _id):
        return self.business

    async def commit(self):
        pass


@pytest.fixture
def whatsapp_business(monkeypatch):
    business = SimpleNamespace(
        id=BUSINESS_ID,
        name="Test Shop",
        is_whatsapp_connected=True,
        encrypted_twilio_auth_token=encrypt_token(AUTH_TOKEN),
        twilio_phone_number=None,
    )

    async def fake_db():
        yield _FakeSession(business)

    queued = []

    async def fake_enqueue(db, business_id, message):
        queued.append(message)
        return True

    app.dependency_overrides[get_db] = fake_db
    monkeypatch.setattr("app.api.webhooks.queue.enqueue", fake_enqueue)
    business.queued = queued
    yield business
    app.dependency_overrides.clear()


def test_twilio_webhook_rejects_unsigned_request(whatsapp_business):
    res = client.post(WEBHOOK_PATH, data={"From": "whatsapp:+234800", "Body": "hi"})
    assert res.status_code == 403


def test_twilio_webhook_accepts_genuine_request(whatsapp_business, monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "https://forr-test.example")
    params = {"From": "whatsapp:+234800", "Body": "hi"}
    # Twilio signs the public URL it called, not the local one the app sees.
    signature = compute_twilio_signature(f"https://forr-test.example{WEBHOOK_PATH}", params, AUTH_TOKEN)
    res = client.post(WEBHOOK_PATH, data=params, headers={"x-twilio-signature": signature})
    assert res.status_code == 200
    # The webhook answers at once with empty TwiML; the worker sends the reply later.
    assert "<Response></Response>" in res.text
    assert [(m.channel, m.customer_identifier, m.content) for m in whatsapp_business.queued] == [
        ("whatsapp", "whatsapp:+234800", "hi")
    ]


def test_twilio_signature_for_a_different_url_is_rejected(whatsapp_business, monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "https://forr-test.example")
    params = {"From": "whatsapp:+234800", "Body": "hi"}
    signature = compute_twilio_signature(f"https://attacker.example{WEBHOOK_PATH}", params, AUTH_TOKEN)
    res = client.post(WEBHOOK_PATH, data=params, headers={"x-twilio-signature": signature})
    assert res.status_code == 403
    assert whatsapp_business.queued == []


TELEGRAM_PATH = f"/api/v1/webhooks/telegram/{BUSINESS_ID}"
TELEGRAM_UPDATE = {"update_id": 42, "message": {"text": "hello", "chat": {"id": 777}, "from": {"first_name": "Ada", "last_name": "O"}}}


def test_telegram_webhook_rejects_a_wrong_secret(whatsapp_business):
    whatsapp_business.is_telegram_connected = True
    res = client.post(TELEGRAM_PATH, json=TELEGRAM_UPDATE, headers={"x-telegram-bot-api-secret-token": "guess"})
    assert res.status_code == 403
    res = client.post(TELEGRAM_PATH, json=TELEGRAM_UPDATE)
    assert res.status_code == 403
    assert whatsapp_business.queued == []


def test_telegram_webhook_queues_a_genuine_update(whatsapp_business):
    from app.services.channels import telegram_secret

    whatsapp_business.is_telegram_connected = True
    res = client.post(TELEGRAM_PATH, json=TELEGRAM_UPDATE, headers={"x-telegram-bot-api-secret-token": telegram_secret(BUSINESS_ID)})
    assert res.status_code == 200
    [message] = whatsapp_business.queued
    assert (message.channel, message.external_id, message.customer_identifier, message.customer_name, message.content) == (
        "telegram", "42", "777", "Ada O", "hello"
    )


def test_channel_parsers_ignore_what_isnt_a_text_message():
    from app.services.channels import parse_telegram_update, parse_twilio_form

    assert parse_telegram_update({"update_id": 1, "edited_message": {"text": "x"}}) is None
    assert parse_telegram_update({"update_id": 1, "message": {"chat": {"id": 1}}}) is None  # a photo, no text
    assert parse_twilio_form({"From": "whatsapp:+1", "Body": ""}) is None
    assert parse_twilio_form({"From": "whatsapp:+1", "Body": "hi", "MessageSid": "SM1"}).external_id == "SM1"


def test_list_routes_answer_without_a_trailing_slash():
    """A slash redirect from the backend makes the browser drop the login header (seen as a 401)."""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    for path in ("/api/v1/notifications", "/api/v1/search?q=ab"):
        res = client.get(path, follow_redirects=False)
        assert res.status_code == 401, (path, res.status_code)  # reaches the route (needs login), no 307


async def test_a_refused_whatsapp_reply_keeps_twilios_reason(monkeypatch):
    from app.services import channels

    class Refused:
        status_code = 400
        text = '{"code": 63007, "message": "Twilio could not find a Channel with the specified From address", "status": 400}'

        def json(self):
            return json.loads(self.text)

    async def refuse(*args, **kwargs):
        return Refused()

    monkeypatch.setattr(channels, "send_whatsapp_message", refuse)
    business = SimpleNamespace(
        is_whatsapp_connected=True,
        twilio_phone_number="whatsapp:+14155238886",
        encrypted_twilio_sid=encrypt_token("AC123"),
        encrypted_twilio_auth_token=encrypt_token(AUTH_TOKEN),
    )
    with pytest.raises(channels.ChannelError, match="Twilio error 63007: Twilio could not find a Channel"):
        await channels.send_text(business, "whatsapp", "whatsapp:+234800", "Hello")


def test_replies_come_from_the_number_the_customer_wrote_to(whatsapp_business, monkeypatch):
    """A mistyped number in Channels made Twilio refuse every reply (error 63007)."""
    monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "https://forr-test.example")
    whatsapp_business.twilio_phone_number = "whatsapp:+2348000000000"  # typed in wrong
    params = {"From": "whatsapp:+234800", "To": "whatsapp:+14155238886", "Body": "hi", "MessageSid": "SM9"}
    signature = compute_twilio_signature(f"https://forr-test.example{WEBHOOK_PATH}", params, AUTH_TOKEN)
    res = client.post(WEBHOOK_PATH, data=params, headers={"x-twilio-signature": signature})
    assert res.status_code == 200
    assert whatsapp_business.twilio_phone_number == "whatsapp:+14155238886"
