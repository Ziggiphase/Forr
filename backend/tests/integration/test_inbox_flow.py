from sqlalchemy import select

from app.database import async_session
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.services import inbox
from app.services.inbox import ESCALATION_HOLDING, FEEDBACK_PROMPT, FEEDBACK_THANKS, process_incoming_message


class FakeAgent:
    """Stands in for the Groq call and records what it was given."""

    def __init__(self, reply="Our red bag is NGN 15,000.", escalate=False, resolved=False):
        self.calls = []
        self.reply, self.escalate, self.resolved = reply, escalate, resolved

    async def __call__(self, business_id, content, conversation_id=None, customer_identifier=None, history=None):
        self.calls.append({"content": content, "history": history})
        return (None if self.escalate else self.reply, self.escalate, self.resolved, False, 42)


async def _send(business, text):
    return await process_incoming_message(business.id, "telegram", "chat-1", "Tunde", text)


async def _conversation(business):
    async with async_session() as db:
        return (await db.execute(select(Conversation).where(Conversation.business_id == business.id))).scalar_one()


async def _messages(business):
    async with async_session() as db:
        conv = (await db.execute(select(Conversation).where(Conversation.business_id == business.id))).scalar_one()
        rows = await db.execute(select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at))
        return [(m.sender_type, m.content) for m in rows.scalars()]


async def _set_status(business, status):
    async with async_session() as db:
        conv = (await db.execute(select(Conversation).where(Conversation.business_id == business.id))).scalar_one()
        conv.status = status
        await db.commit()


async def test_agent_sees_the_conversation_so_far(business, monkeypatch):
    agent = FakeAgent()
    monkeypatch.setattr(inbox, "generate_agent_response", agent)

    await _send(business, "Do you have the red bag?")
    await _send(business, "How much is it?")

    assert agent.calls[0]["history"] == []
    assert agent.calls[1]["history"] == [
        {"role": "user", "content": "Do you have the red bag?"},
        {"role": "assistant", "content": "Our red bag is NGN 15,000."},
    ]


async def test_new_question_after_feedback_prompt_gets_an_answer(business, monkeypatch):
    monkeypatch.setattr(inbox, "generate_agent_response", FakeAgent(reply="Glad to help!", resolved=True))
    reply = await _send(business, "thanks")
    assert reply.endswith(FEEDBACK_PROMPT)
    assert (await _conversation(business)).status == "resolved_pending_feedback"

    # Instead of 👍/👎, the customer asks something new: the AI must still answer.
    monkeypatch.setattr(inbox, "generate_agent_response", FakeAgent(reply="Yes, we deliver in Ibadan."))
    reply = await _send(business, "Do you deliver?")
    assert reply == "Yes, we deliver in Ibadan."
    assert (await _conversation(business)).status == "ai_handling"


async def test_thumbs_up_is_recorded_and_shown_in_inbox(business, monkeypatch):
    monkeypatch.setattr(inbox, "generate_agent_response", FakeAgent(reply="Bye!", resolved=True))
    await _send(business, "thanks, that's all")

    agent = FakeAgent()
    monkeypatch.setattr(inbox, "generate_agent_response", agent)
    reply = await _send(business, "👍")

    assert reply == FEEDBACK_THANKS
    assert agent.calls == []  # feedback doesn't cost an AI call
    conv = await _conversation(business)
    assert conv.satisfaction == "up" and conv.status == "ai_handling"
    assert (await _messages(business))[-2:] == [("customer", "👍"), ("ai", FEEDBACK_THANKS)]


async def test_escalation_tells_the_customer_and_flags_the_owner(business, monkeypatch):
    monkeypatch.setattr(inbox, "generate_agent_response", FakeAgent(escalate=True))
    reply = await _send(business, "Can I pay in instalments?")

    assert reply == ESCALATION_HOLDING
    assert (await _conversation(business)).status == "needs_human"

    # Once the owner is needed, the AI stays out of it.
    agent = FakeAgent()
    monkeypatch.setattr(inbox, "generate_agent_response", agent)
    assert await _send(business, "Hello?") is None
    assert agent.calls == []


async def test_agent_mode_off_sends_everything_to_the_owner(business, monkeypatch):
    async with async_session() as db:
        biz = await db.get(Business, business.id)
        biz.agent_enabled = False
        await db.commit()

    agent = FakeAgent()
    monkeypatch.setattr(inbox, "generate_agent_response", agent)
    assert await _send(business, "Hi, is the shop open?") is None
    assert agent.calls == []
    assert (await _conversation(business)).status == "needs_human"
    assert (await _messages(business)) == [("customer", "Hi, is the shop open?")]


async def test_resolved_conversation_reopens_for_the_agent(business, monkeypatch):
    agent = FakeAgent()
    monkeypatch.setattr(inbox, "generate_agent_response", agent)
    await _send(business, "hello")
    await _set_status(business, "resolved")

    reply = await _send(business, "one more question")
    assert reply == agent.reply
    assert (await _conversation(business)).status == "ai_handling"
