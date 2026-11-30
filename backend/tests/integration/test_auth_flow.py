"""Sign-up, verification, log in, password reset and contact, through the real API."""
from fastapi.testclient import TestClient

from app.database import engine
from app.main import app


def _capture_emails(monkeypatch):
    """Record account emails instead of sending them; returns the list of (to, token)."""
    sent = []

    async def fake_verify(to, token):
        sent.append(("verify", to, token))
        return True

    async def fake_reset(to, token):
        sent.append(("reset", to, token))
        return True

    monkeypatch.setattr("app.api.auth.send_verification_email", fake_verify)
    monkeypatch.setattr("app.api.auth.send_password_reset_email", fake_reset)
    return sent


def _login(client, email, password):
    return client.post("/api/v1/auth/login", data={"username": email, "password": password})


async def test_signup_needs_only_name_email_password_and_verification(monkeypatch):
    sent = _capture_emails(monkeypatch)
    await engine.dispose()
    client = TestClient(app)

    res = client.post("/api/v1/auth/signup", json={"name": "Ada", "email": "ada@example.com", "password": "password-123"})
    assert res.status_code == 201, res.text

    # Not verified yet: 403 so the page can offer a resend.
    assert _login(client, "ada@example.com", "password-123").status_code == 403
    assert client.post("/api/v1/auth/resend-verification", json={"email": "ada@example.com"}).status_code == 200
    assert [kind for kind, *_ in sent] == ["verify", "verify"]

    assert client.get("/api/v1/auth/verify-email", params={"token": sent[-1][2]}).status_code == 200
    res = _login(client, "ada@example.com", "password-123")
    assert res.status_code == 200 and res.json()["access_token"]


async def test_duplicate_email_is_refused(monkeypatch):
    _capture_emails(monkeypatch)
    await engine.dispose()
    client = TestClient(app)
    body = {"name": "Ada", "email": "dup@example.com", "password": "password-123"}
    assert client.post("/api/v1/auth/signup", json=body).status_code == 201
    assert client.post("/api/v1/auth/signup", json=body).status_code == 400


async def test_password_reset_works_once(monkeypatch):
    sent = _capture_emails(monkeypatch)
    await engine.dispose()
    client = TestClient(app)
    client.post("/api/v1/auth/signup", json={"name": "Bola", "email": "bola@example.com", "password": "old-password-1"})

    # Unknown emails get the same answer and no email.
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    known = client.post("/api/v1/auth/forgot-password", json={"email": "bola@example.com"})
    assert unknown.status_code == known.status_code == 200
    assert unknown.json() == known.json()
    token = [t for kind, _, t in sent if kind == "reset"]
    assert len(token) == 1

    assert client.post("/api/v1/auth/reset-password", json={"token": token[0], "password": "new-password-2"}).status_code == 200
    assert client.post("/api/v1/auth/reset-password", json={"token": token[0], "password": "third-password-3"}).status_code == 400

    assert _login(client, "bola@example.com", "old-password-1").status_code == 401
    # The emailed link proved the address, so the account can now log in.
    assert _login(client, "bola@example.com", "new-password-2").status_code == 200


async def test_contact_form_validates_and_accepts(monkeypatch):
    calls = []

    async def fake_send(to, subject, body, reply_to=None):
        calls.append((to, reply_to))
        return True

    monkeypatch.setattr("app.api.contact.send_email", fake_send)
    monkeypatch.setattr("app.api.contact.settings.CONTACT_EMAIL", "team@example.com")
    client = TestClient(app)
    assert client.post("/api/v1/contact", json={"name": "Chi", "email": "chi@example.com", "message": "short"}).status_code == 422
    res = client.post("/api/v1/contact", json={"name": "Chi", "email": "chi@example.com", "message": "Hello, I have a question about plans."})
    assert res.status_code == 200
    assert calls == [("team@example.com", "chi@example.com")]
