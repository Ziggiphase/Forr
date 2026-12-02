"""User A can never read or change user B's business (roadmap 13d). Every business-scoped route
must answer a stranger with 404, exactly as if the business didn't exist."""
import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.product import Product
from app.models.user import User

B = "{biz}"
ROUTES = [
    ("GET", f"/api/v1/businesses/{B}", None),
    ("PUT", f"/api/v1/businesses/{B}", {"name": "x", "business_type": "x", "address": "x", "size": "1-10", "service_mode": "both"}),
    ("DELETE", f"/api/v1/businesses/{B}", None),
    ("GET", f"/api/v1/businesses/{B}/overview", None),
    ("GET", f"/api/v1/businesses/{B}/channels", None),
    ("GET", f"/api/v1/businesses/{B}/payout", None),
    ("GET", f"/api/v1/businesses/{B}/orders", None),
    ("GET", f"/api/v1/businesses/{B}/analytics", None),
    ("GET", f"/api/v1/businesses/{B}/billing/status", None),
    ("POST", f"/api/v1/businesses/{B}/billing/upgrade", {"plan": "pro"}),
    ("GET", f"/api/v1/businesses/{B}/products", None),
    ("POST", f"/api/v1/businesses/{B}/products", {"name": "x", "price_kobo": 100, "category": "x"}),
    ("PUT", f"/api/v1/businesses/{B}/products/{{product}}", {"name": "stolen"}),
    ("DELETE", f"/api/v1/businesses/{B}/products/{{product}}", None),
    ("GET", f"/api/v1/businesses/{B}/conversations", None),
    ("GET", "/api/v1/conversations/{conv}/messages", None),
    ("POST", "/api/v1/conversations/{conv}/messages", {"content": "hi"}),
    ("PUT", "/api/v1/conversations/{conv}/status", {"status": "manual"}),
    ("PUT", "/api/v1/conversations/{conv}/read", None),
    ("PUT", f"/api/v1/businesses/{B}/agent-config", {"agent_knowledge": {}, "agent_tone": "x"}),
    ("PUT", f"/api/v1/businesses/{B}/agent-mode", {"agent_enabled": False}),
    ("POST", f"/api/v1/businesses/{B}/integrations/telegram", {"token": "1:x"}),
    ("DELETE", f"/api/v1/businesses/{B}/integrations/telegram", None),
    ("POST", f"/api/v1/businesses/{B}/integrations/whatsapp", {"twilio_sid": "AC1", "twilio_auth_token": "x"}),
    ("DELETE", f"/api/v1/businesses/{B}/integrations/whatsapp", None),
    ("POST", f"/api/v1/businesses/{B}/subaccount", {"bank_code": "1", "account_number": "0123456789", "account_name": "x", "bank_name": "x"}),
    ("POST", f"/api/v1/businesses/{B}/agent/test", {"message": "hi"}),
    ("POST", f"/api/v1/businesses/{B}/agent/test/rating", {"rating": "up", "message": "q", "reply": "a"}),
    ("POST", f"/api/v1/businesses/{B}/products/import-stats", {"file_type": "csv", "rows_read": 1, "rows_imported": 1, "rows_edited": 0, "rows_removed": 0}),
]


@pytest.fixture
async def stranger_and_ids(business):
    async with async_session() as db:
        db.add(User(name="Eve", email="eve@example.com", password_hash="x", is_active=True, is_email_verified=True))
        product = Product(business_id=business.id, name="Bag", price_kobo=10_000, quantity=1, category="x", status="active")
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="c1")
        db.add_all([product, conv])
        await db.commit()
        ids = {"biz": str(business.id), "product": str(product.id), "conv": str(conv.id)}
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token('eve@example.com')}"
    return client, ids


@pytest.mark.parametrize("method,path,body", ROUTES, ids=[f"{m} {p}" for m, p, _ in ROUTES])
async def test_strangers_get_404(stranger_and_ids, method, path, body):
    client, ids = stranger_and_ids
    url = path.replace("{biz}", ids["biz"]).replace("{product}", ids["product"]).replace("{conv}", ids["conv"])
    res = client.request(method, url, json=body)
    assert res.status_code == 404, f"{method} {url} -> {res.status_code} {res.text[:120]}"
