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


@pytest.fixture
def whatsapp_business(monkeypatch):
    business = SimpleNamespace(
        id=BUSINESS_ID,
        name="Test Shop",
        is_whatsapp_connected=True,
        encrypted_twilio_auth_token=encrypt_token(AUTH_TOKEN),
    )

    async def fake_db():
        yield _FakeSession(business)

    async def fake_process(**kwargs):
        return "Hello from Forr & friends <3"

    app.dependency_overrides[get_db] = fake_db
    monkeypatch.setattr("app.services.inbox.process_incoming_message", fake_process)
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
    # Characters like & and < must be escaped, or Twilio can't read the reply.
    assert "<Message>Hello from Forr &amp; friends &lt;3</Message>" in res.text


def test_twilio_signature_for_a_different_url_is_rejected(whatsapp_business, monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "https://forr-test.example")
    params = {"From": "whatsapp:+234800", "Body": "hi"}
    signature = compute_twilio_signature(f"https://attacker.example{WEBHOOK_PATH}", params, AUTH_TOKEN)
    res = client.post(WEBHOOK_PATH, data=params, headers={"x-twilio-signature": signature})
    assert res.status_code == 403


def test_list_routes_answer_without_a_trailing_slash():
    """A slash redirect from the backend makes the browser drop the login header (seen as a 401)."""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    for path in ("/api/v1/notifications", "/api/v1/search?q=ab"):
        res = client.get(path, follow_redirects=False)
        assert res.status_code == 401, (path, res.status_code)  # reaches the route (needs login), no 307
