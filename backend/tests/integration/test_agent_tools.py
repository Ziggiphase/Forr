"""The agent's tool flow with Groq stubbed out (roadmap 13d): reply, hand-off, resolve, payment link."""
import asyncio
import json

import pytest
from sqlalchemy import func, select

from app.database import async_session
from app.models.business import Business
from app.models.payment import Payment
from app.models.product import Product
from app.models.usage_event import UsageEvent
from app.services import agent as agent_module
from app.services.agent import AgentUnavailable, generate_agent_response


class FakeGroq:
    """Stands in for httpx.AsyncClient: records the request and returns a canned completion."""

    def __init__(self, message: dict, status: int = 200, tokens: int = 50):
        self.message, self.status, self.tokens, self.requests = message, status, tokens, []

    def __call__(self, *args, **kwargs):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, headers=None, json=None, timeout=None):
        self.requests.append(json)
        fake = self

        class Res:
            status_code = fake.status

            def json(self):
                return {"choices": [{"message": fake.message}], "usage": {"total_tokens": fake.tokens, "prompt_tokens": fake.tokens - 17, "completion_tokens": 17}}

        return Res()


def tool_call(name: str, arguments: dict | None = None) -> dict:
    return {"content": None, "tool_calls": [{"function": {"name": name, "arguments": json.dumps(arguments or {})}}]}


@pytest.fixture
async def shop(business, monkeypatch):
    monkeypatch.setattr(agent_module.settings, "GROQ_API_KEY", "test-key")
    async with async_session() as db:
        biz = await db.get(Business, business.id)
        biz.paystack_subaccount_code = "ACCT_test"
        db.add(Product(business_id=biz.id, name="Red bag", price_kobo=1_500_000, quantity=4, category="Bags", status="active"))
        db.add(Product(business_id=biz.id, name="Old stock", price_kobo=99_900, quantity=1, category="Bags", status="draft"))
        await db.commit()
    return business


def _install(monkeypatch, fake: FakeGroq) -> FakeGroq:
    monkeypatch.setattr(agent_module.httpx, "AsyncClient", fake)
    return fake


async def test_plain_reply_uses_only_active_products_and_counts_tokens(shop, monkeypatch):
    fake = _install(monkeypatch, FakeGroq({"content": "The red bag is NGN 15,000."}, tokens=77))
    reply, escalate, resolved, limit, tokens = await generate_agent_response(shop.id, "How much is the red bag?")
    assert (reply, escalate, resolved, limit, tokens) == ("The red bag is NGN 15,000.", False, False, False, 77)

    system = fake.requests[0]["messages"][0]["content"]
    assert "Red bag" in system and "NGN 15,000" in system and "Old stock" not in system  # drafts never offered
    tools = {t["function"]["name"] for t in fake.requests[0]["tools"]}
    assert tools == {"escalate_to_human", "mark_resolved", "generate_payment_link"}
    async with async_session() as db:
        events = (await db.execute(select(UsageEvent).where(UsageEvent.business_id == shop.id))).scalars().all()
    assert [(e.total_tokens, e.prompt_tokens, e.completion_tokens, e.model) for e in events] == [(77, 60, 17, "openai/gpt-oss-120b")]


async def test_two_replies_at_the_same_moment_both_count(shop, monkeypatch):
    """Roadmap 13c: the old read-modify-write counter could lose one of these."""
    _install(monkeypatch, FakeGroq({"content": "Hi!"}, tokens=40))
    await asyncio.gather(*(generate_agent_response(shop.id, f"Hello {i}") for i in range(2)))
    async with async_session() as db:
        total = (await db.execute(select(func.sum(UsageEvent.total_tokens)).where(UsageEvent.business_id == shop.id))).scalar()
    assert total == 80


async def test_escalate_and_resolve_tools(shop, monkeypatch):
    _install(monkeypatch, FakeGroq(tool_call("escalate_to_human")))
    assert (await generate_agent_response(shop.id, "Can I pay in dollars?"))[:3] == (None, True, False)
    _install(monkeypatch, FakeGroq(tool_call("mark_resolved")))
    assert (await generate_agent_response(shop.id, "Thanks, bye"))[:3] == (None, False, True)


async def test_payment_link_prices_from_the_catalogue_not_the_ai(shop, monkeypatch):
    # The model tries to slip in a price; only the product reference and quantity are used.
    _install(monkeypatch, FakeGroq(tool_call("generate_payment_link", {"items": [{"ref": "P1", "quantity": 2, "price": 1}]})))
    reply, escalate, *_ = await generate_agent_response(shop.id, "I'll take 2 red bags", customer_identifier="chat-9")
    assert not escalate
    assert "Total: NGN 30,000" in reply and "/pay/forr_" in reply
    async with async_session() as db:
        payment = (await db.execute(select(Payment).where(Payment.business_id == shop.id))).scalar_one()
        assert payment.amount == 3_000_000 and payment.status == "pending"
        assert payment.items == [{"product_id": payment.items[0]["product_id"], "name": "Red bag", "quantity": 2, "unit_price_kobo": 1_500_000}]


async def test_an_unknown_product_asks_again_instead_of_charging(shop, monkeypatch):
    _install(monkeypatch, FakeGroq(tool_call("generate_payment_link", {"items": [{"ref": "P99", "quantity": 1}]})))
    reply, *_ = await generate_agent_response(shop.id, "Buy the blue one")
    assert "couldn't put that order together" in reply
    async with async_session() as db:
        assert (await db.execute(select(Payment).where(Payment.business_id == shop.id))).first() is None


async def test_groq_errors_raise_for_the_fallback(shop, monkeypatch):
    _install(monkeypatch, FakeGroq({"content": "x"}, status=500))
    with pytest.raises(AgentUnavailable):
        await generate_agent_response(shop.id, "hello")
