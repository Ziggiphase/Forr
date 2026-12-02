"""Email goes through Brevo's HTTPS API when it's configured (free hosts block SMTP)."""
import httpx

from app.config import settings
from app.services import email


class _Response:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text


def _configure(monkeypatch, **values):
    defaults = {"BREVO_API_KEY": None, "EMAIL_FROM": None, "SMTP_USER": None, "SMTP_PASS": None}
    for key, value in {**defaults, **values}.items():
        monkeypatch.setattr(settings, key, value)


async def test_brevo_is_used_when_configured(monkeypatch):
    _configure(monkeypatch, BREVO_API_KEY="xkeysib-test", SMTP_USER="shop@gmail.com", SMTP_PASS="app-password")
    calls = []

    async def fake_post(self, url, json=None, headers=None):
        calls.append((url, json, headers))
        return _Response(201)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    monkeypatch.setattr(email, "_send_smtp", lambda *a: (_ for _ in ()).throw(AssertionError("SMTP used")))

    assert await email.send_email("ada@example.com", "Verify", "Open the link", reply_to="help@example.com") is True
    [(url, payload, headers)] = calls
    assert url == email.BREVO_URL and headers["api-key"] == "xkeysib-test"
    assert payload["sender"] == {"email": "shop@gmail.com", "name": "Forr"}  # EMAIL_FROM falls back to SMTP_USER
    assert payload["to"] == [{"email": "ada@example.com"}] and payload["textContent"] == "Open the link"
    assert payload["replyTo"] == {"email": "help@example.com"}


async def test_a_refused_email_reports_false(monkeypatch):
    _configure(monkeypatch, BREVO_API_KEY="xkeysib-test", EMAIL_FROM="hello@forr.example")

    async def refuse(self, url, json=None, headers=None):
        return _Response(400, '{"message":"sender not verified"}')

    monkeypatch.setattr(httpx.AsyncClient, "post", refuse)
    assert await email.send_email("ada@example.com", "Verify", "Open the link") is False


async def test_without_any_email_settings_the_email_is_only_logged(monkeypatch):
    _configure(monkeypatch)
    assert await email.send_email("ada@example.com", "Verify", "Open the link") is False
