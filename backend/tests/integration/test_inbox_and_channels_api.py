"""Inbox list previews, owner status changes, Channels info and product bulk import, through the API."""
from fastapi.testclient import TestClient

from app.api import businesses as businesses_api
from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def _client(business) -> TestClient:
    async with async_session() as db:
        email = (await db.get(User, business.owner_id)).email
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def test_conversation_list_has_last_message_and_resolve_is_allowed(business):
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="c1", status="ai_handling")
        db.add(conv)
        await db.flush()
        db.add_all([
            Message(conversation_id=conv.id, sender_type="customer", content="first"),
            Message(conversation_id=conv.id, sender_type="ai", content="latest reply"),
        ])
        await db.commit()
        conv_id = conv.id
    client = await _client(business)

    rows = client.get(f"/api/v1/businesses/{business.id}/conversations").json()
    assert rows[0]["last_message"] in {"first", "latest reply"}  # same timestamp in a fast test; one of them
    assert rows[0]["last_sender"] in {"customer", "ai"}
    assert client.put(f"/api/v1/conversations/{conv_id}/status", json={"status": "resolved"}).status_code == 200
    assert client.put(f"/api/v1/conversations/{conv_id}/status", json={"status": "deleted"}).status_code == 400


async def test_channels_info_and_whatsapp_number(business, monkeypatch):
    async def accept(sid, token):
        return True

    async def reject(sid, token):
        return False

    monkeypatch.setattr(businesses_api.settings, "PUBLIC_BASE_URL", "https://example.ngrok.app/")
    client = await _client(business)

    info = client.get(f"/api/v1/businesses/{business.id}/channels").json()
    assert info["whatsapp"] == {
        "connected": False,
        "phone_number": None,
        "webhook_url": f"https://example.ngrok.app/api/v1/webhooks/twilio/whatsapp/{business.id}",
    }

    monkeypatch.setattr(businesses_api, "twilio_credentials_work", reject)
    bad = client.post(f"/api/v1/businesses/{business.id}/integrations/whatsapp", json={"twilio_sid": "AC1", "twilio_auth_token": "x"})
    assert bad.status_code == 400

    monkeypatch.setattr(businesses_api, "twilio_credentials_work", accept)
    ok = client.post(
        f"/api/v1/businesses/{business.id}/integrations/whatsapp",
        json={"twilio_sid": "AC1", "twilio_auth_token": "x", "twilio_phone_number": "+1 415 523 8886"},
    )
    assert ok.status_code == 200
    info = client.get(f"/api/v1/businesses/{business.id}/channels").json()
    assert info["whatsapp"]["connected"] is True
    assert info["whatsapp"]["phone_number"] == "+14155238886"


async def test_bulk_import_keeps_the_status_sent(business):
    client = await _client(business)
    rows = [
        {"name": "Tote", "price_kobo": 850_000, "quantity": 3, "category": "Other", "status": "active"},
        {"name": "Scarf", "price_kobo": 200_000, "quantity": 1, "category": "Other", "status": "draft"},
    ]
    assert client.post(f"/api/v1/businesses/{business.id}/products/bulk", json=rows).status_code == 201
    stored = {p["name"]: p["status"] for p in client.get(f"/api/v1/businesses/{business.id}/products").json()}
    assert stored == {"Tote": "active", "Scarf": "draft"}


async def test_prices_are_whole_kobo(business):
    """Roadmap 13c: prices are stored and returned as whole kobo; naira is only for display."""
    client = await _client(business)
    url = f"/api/v1/businesses/{business.id}/products"
    made = client.post(url, json={"name": "Tote", "price_kobo": 850_050, "quantity": 1, "category": "Bags"})
    assert made.status_code == 201 and made.json()["price_kobo"] == 850_050
    for bad in (8500.5, 0, -100):  # fractions of a kobo, free, negative
        assert client.post(url, json={"name": "Bad", "price_kobo": bad, "category": "Bags"}).status_code == 422, bad
    pid = made.json()["id"]
    assert client.put(f"{url}/{pid}", json={"price_kobo": 0}).status_code == 422
    assert client.put(f"{url}/{pid}", json={"price_kobo": 900_000}).json()["price_kobo"] == 900_000


async def test_upload_rejects_big_and_unknown_files(business):
    client = await _client(business)
    big = client.post(f"/api/v1/businesses/{business.id}/products/upload/parse", files={"file": ("big.csv", b"a" * (5 * 1024 * 1024 + 1))})
    assert big.status_code == 400 and "5 MB" in big.json()["detail"]
    for name in ("list.txt", "catalogue.pdf", "catalogue.docx"):  # only CSV and Excel
        odd = client.post(f"/api/v1/businesses/{business.id}/products/upload/parse", files={"file": (name, b"name,price")})
        assert odd.status_code == 400 and "CSV file or an Excel file" in odd.json()["detail"], name
    csv = client.post(
        f"/api/v1/businesses/{business.id}/products/upload/parse",
        files={"file": ("LIST.CSV", b"Product,Price\nTote,8500\n")},
    )
    assert csv.status_code == 200 and csv.json()["data"] == [{"Product": "Tote", "Price": "8500"}]
    # Excel on Windows saves "CSV" as Windows-1252, not UTF-8.
    excel_csv = client.post(
        f"/api/v1/businesses/{business.id}/products/upload/parse",
        files={"file": ("list.csv", "Product name,Description\nCafé chair,Naïve oak\n".encode("cp1252"))},
    )
    assert excel_csv.status_code == 200 and excel_csv.json()["data"] == [{"Product name": "Café chair", "Description": "Naïve oak"}]


async def test_the_excel_template_layout_is_read(business):
    import io

    import openpyxl

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["Product name", "Stock", "Description", "Price (₦)"])
    sheet.append(["Ankara tote bag", 12, "Hand-sewn, 40 x 35 cm", 8500])
    buffer = io.BytesIO()
    book.save(buffer)
    client = await _client(business)
    res = client.post(f"/api/v1/businesses/{business.id}/products/upload/parse", files={"file": ("products.xlsx", buffer.getvalue())})
    assert res.status_code == 200
    assert res.json() == {
        "headers": ["Product name", "Stock", "Description", "Price (₦)"],
        "data": [{"Product name": "Ankara tote bag", "Stock": 12, "Description": "Hand-sewn, 40 x 35 cm", "Price (₦)": 8500}],
    }


async def test_a_reply_the_channel_rejects_is_not_saved(business, monkeypatch):
    from app.api import inbox as inbox_api
    from app.core.encryption import encrypt_token
    from app.models.business import Business

    class Rejected:
        status_code = 401
        text = "Unauthorized"

    async def reject(*args, **kwargs):
        return Rejected()

    async with async_session() as db:
        biz = await db.get(Business, business.id)
        biz.encrypted_telegram_token = encrypt_token("000:bad")
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="c9", status="manual")
        db.add(conv)
        await db.commit()
        conv_id = conv.id
    monkeypatch.setattr(inbox_api.channels, "send_telegram_message", reject)
    client = await _client(business)

    res = client.post(f"/api/v1/conversations/{conv_id}/messages", json={"content": "Hello"})
    assert res.status_code == 502
    assert client.get(f"/api/v1/conversations/{conv_id}/messages").json() == []


async def test_connecting_telegram_checks_the_token_and_points_the_webhook(business, monkeypatch):
    from app.api import businesses as businesses_api

    pointed, removed = [], []

    async def get_me(token):
        return {"username": "AdaShopBot"} if token == "123:good" else None

    async def point(token, business_id):
        pointed.append((token, business_id))
        return "webhook"

    async def remove(token):
        removed.append(token)

    monkeypatch.setattr(businesses_api, "telegram_get_me", get_me)
    monkeypatch.setattr(businesses_api, "telegram_point_webhook", point)
    monkeypatch.setattr(businesses_api, "telegram_remove_webhook", remove)
    client = await _client(business)
    base = f"/api/v1/businesses/{business.id}"

    assert client.post(f"{base}/integrations/telegram", json={"token": "nope"}).status_code == 400
    assert client.get(f"{base}/channels").json()["telegram"]["connected"] is False

    res = client.post(f"{base}/integrations/telegram", json={"token": " 123:good "})
    assert res.status_code == 200 and res.json()["bot_username"] == "AdaShopBot"
    assert pointed == [("123:good", business.id)]
    telegram = client.get(f"{base}/channels").json()["telegram"]
    assert telegram["connected"] is True and telegram["bot_username"] == "AdaShopBot"

    assert client.delete(f"{base}/integrations/telegram").status_code == 204
    assert removed == ["123:good"]
    telegram = client.get(f"{base}/channels").json()["telegram"]
    assert telegram["connected"] is False and telegram["bot_username"] is None


async def test_the_database_refuses_unknown_conversation_statuses(business):
    import pytest
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="c-status")
        db.add(conv)
        await db.commit()
        conv_id = conv.id
        with pytest.raises(IntegrityError, match="ck_conversations_status"):
            await db.execute(text("UPDATE conversations SET status = 'archived' WHERE id = :id"), {"id": conv_id})
        await db.rollback()
    client = await _client(business)
    # The owner can't pick statuses only the agent sets.
    res = client.put(f"/api/v1/conversations/{conv_id}/status", json={"status": "resolved_pending_feedback"})
    assert res.status_code == 400
    assert client.put(f"/api/v1/conversations/{conv_id}/status", json={"status": "resolved"}).json()["new_status"] == "resolved"
