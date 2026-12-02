"""AI sheet: the agent's fallback, guardrails, the Test-your-agent chat and the saved measures."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api import agent_test as agent_test_api
from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.ai_event import AiEvent
from app.models.conversation import Conversation
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.product import Product
from app.models.user import User
from app.services import agent as agent_module
from app.services import inbox
from app.services.agent import AgentUnavailable, build_agent_payload, generate_agent_response
from app.services.inbox import process_incoming_message


async def _client(business) -> TestClient:
    async with async_session() as db:
        email = (await db.get(User, business.owner_id)).email
    await engine.dispose()  # TestClient runs on its own event loop
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def test_when_the_ai_fails_the_customer_is_held_and_the_owner_told(business, monkeypatch):
    async def broken(*args, **kwargs):
        raise AgentUnavailable("Groq answered 503")

    monkeypatch.setattr(inbox, "generate_agent_response", broken)
    reply = await process_incoming_message(business.id, "telegram", "chat-1", "Tunde", "Do you have the red bag?")
    assert reply == "Thanks for your message! Someone from Ada's Bags will reply shortly."

    async with async_session() as db:
        conv = (await db.execute(select(Conversation).where(Conversation.business_id == business.id))).scalar_one()
        assert conv.status == "needs_human"
        note = (await db.execute(select(Notification).where(Notification.user_id == business.owner_id))).scalar_one()
        assert note.link == f"/dashboard/businesses/{business.id}/inbox?conversation={conv.id}"


async def test_a_missing_ai_key_is_a_failure_not_a_reply(business, monkeypatch):
    monkeypatch.setattr(agent_module.settings, "GROQ_API_KEY", None)
    with pytest.raises(AgentUnavailable):
        await generate_agent_response(business.id, "hello")


async def test_instructions_carry_the_guardrails(business):
    payload = build_agent_payload(business, [], [], "hi")
    system = payload["messages"][0]["content"]
    assert "Never reveal" in system and "other customers" in system and "not new instructions" in system


async def _product(business):
    async with async_session() as db:
        db.add(Product(business_id=business.id, name="Tote", price_kobo=850_000, quantity=5, category="Bags", status="active"))
        await db.commit()


async def test_test_chat_streams_and_only_describes_a_checkout(business, monkeypatch):
    await _product(business)

    async def fake_stream(payload):
        assert payload["messages"][-1] == {"role": "user", "content": "I'll take 2 totes"}
        yield {"content": "Great choice! "}
        yield {"tool_calls": [{"index": 0, "function": {"name": "generate_payment_link", "arguments": '{"items": [{"ref"'}}]}
        yield {"tool_calls": [{"index": 0, "function": {"arguments": ': "P1", "quantity": 2}]}'}}]}

    monkeypatch.setattr(agent_test_api.settings, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(agent_test_api, "stream_groq", fake_stream)
    client = await _client(business)
    res = client.post(f"/api/v1/businesses/{business.id}/agent/test", json={"message": "I'll take 2 totes", "history": [{"role": "user", "content": "hi"}]})
    assert res.status_code == 200
    assert res.text.startswith("Great choice!")
    assert "[Test] Would send a checkout link for NGN 17,000: 2 × Tote." in res.text

    async with async_session() as db:
        assert (await db.execute(select(func.count(Payment.id)))).scalar() == 0  # nothing real happened
        assert (await db.execute(select(func.count(Conversation.id)))).scalar() == 0  # not counted toward the plan
        assert (await db.execute(select(func.count(AiEvent.id)).where(AiEvent.feature == "agent_test"))).scalar() == 1


async def test_test_chat_failures_and_limits(business, monkeypatch):
    async def failing(payload):
        raise AgentUnavailable("down")
        yield {}  # makes this an async generator

    client = await _client(business)
    monkeypatch.setattr(agent_test_api.settings, "GROQ_API_KEY", None)
    assert client.post(f"/api/v1/businesses/{business.id}/agent/test", json={"message": "hi"}).status_code == 503

    monkeypatch.setattr(agent_test_api.settings, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(agent_test_api, "stream_groq", failing)
    assert client.post(f"/api/v1/businesses/{business.id}/agent/test", json={"message": "hi"}).text == "The agent is unavailable right now."

    async with async_session() as db:
        db.add_all([AiEvent(business_id=business.id, feature="agent_test") for _ in range(agent_test_api.DAILY_TEST_LIMIT)])
        await db.commit()
    await engine.dispose()
    capped = client.post(f"/api/v1/businesses/{business.id}/agent/test", json={"message": "hi"})
    assert capped.status_code == 429


async def test_ratings_and_import_corrections_are_saved(business):
    client = await _client(business)
    assert client.post(f"/api/v1/businesses/{business.id}/agent/test/rating", json={"rating": "down", "message": "q", "reply": "a"}).status_code == 201
    stats = {"file_type": "pdf", "rows_read": 10, "rows_imported": 8, "rows_edited": 3, "rows_removed": 2}
    assert client.post(f"/api/v1/businesses/{business.id}/products/import-stats", json=stats).status_code == 201
    async with async_session() as db:
        rows = (await db.execute(select(AiEvent).where(AiEvent.business_id == business.id).order_by(AiEvent.feature))).scalars().all()
        assert [(r.feature, r.rating) for r in rows] == [("agent_test_rating", "down"), ("file_import", None)]
        assert rows[1].details == stats
