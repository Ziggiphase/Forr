"""The incoming-message queue (roadmap 13b): duplicates ignored, replies sent, failures retried."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.database import async_session
from app.models.inbound_event import InboundEvent
from app.services import queue
from app.services.channels import ChannelError, IncomingMessage


def _message(external_id="u1", text="Do you have the tote?"):
    return IncomingMessage("telegram", external_id, "777", "Ada", text)


async def _events():
    async with async_session() as db:
        return (await db.execute(select(InboundEvent).order_by(InboundEvent.created_at))).scalars().all()


async def test_a_repeated_delivery_is_queued_once(business):
    async with async_session() as db:
        assert await queue.enqueue(db, business.id, _message()) is True
        assert await queue.enqueue(db, business.id, _message()) is False
        assert await queue.enqueue(db, business.id, _message("u2")) is True
    assert [e.external_id for e in await _events()] == ["u1", "u2"]


async def test_the_worker_answers_and_sends_the_reply(business, monkeypatch):
    sent, handled = [], []

    async def fake_process(*args, **kwargs):
        handled.append(args)
        return "Yes, it's in stock."

    async def fake_send(biz, channel, to, text):
        sent.append((biz.id, channel, to, text))

    monkeypatch.setattr(queue.inbox, "process_incoming_message", fake_process)
    monkeypatch.setattr(queue, "send_text", fake_send)
    async with async_session() as db:
        await queue.enqueue(db, business.id, _message())

    assert await queue.run_once() is True
    assert await queue.run_once() is False  # nothing left
    assert handled == [(business.id, "telegram", "777", "Ada", "Do you have the tote?")]
    assert sent == [(business.id, "telegram", "777", "Yes, it's in stock.")]
    [event] = await _events()
    assert (event.status, event.attempts, event.last_error) == ("done", 1, None)


async def test_a_failing_message_is_retried_then_marked_failed(business, monkeypatch):
    async def broken(*args, **kwargs):
        raise RuntimeError("AI down")

    monkeypatch.setattr(queue.inbox, "process_incoming_message", broken)
    async with async_session() as db:
        await queue.enqueue(db, business.id, _message())

    for attempt in range(1, queue.MAX_ATTEMPTS + 1):
        assert await queue.run_once() is True
        [event] = await _events()
        assert event.attempts == attempt and "AI down" in event.last_error
        if attempt < queue.MAX_ATTEMPTS:
            assert event.status == "pending" and event.available_at > datetime.now(timezone.utc)
            assert await queue.run_once() is False  # waiting for its retry time
            async with async_session() as db:
                await db.execute(update(InboundEvent).values(available_at=datetime.now(timezone.utc)))
                await db.commit()
    assert event.status == "failed"


async def test_an_undelivered_reply_is_recorded_not_retried(business, monkeypatch):
    async def fake_process(*args, **kwargs):
        return "Hello"

    async def refuse(*args):
        raise ChannelError("Telegram didn't accept the message")

    monkeypatch.setattr(queue.inbox, "process_incoming_message", fake_process)
    monkeypatch.setattr(queue, "send_text", refuse)
    async with async_session() as db:
        await queue.enqueue(db, business.id, _message())

    assert await queue.run_once() is True
    [event] = await _events()
    assert event.status == "done" and "not delivered" in event.last_error


async def test_a_message_left_by_a_crashed_worker_is_picked_up_again(business, monkeypatch):
    async def fake_process(*args, **kwargs):
        return None  # e.g. Agent Mode off: nothing to send

    monkeypatch.setattr(queue.inbox, "process_incoming_message", fake_process)
    async with async_session() as db:
        await queue.enqueue(db, business.id, _message())
        await db.execute(
            update(InboundEvent).values(
                status="processing", attempts=1, claimed_at=datetime.now(timezone.utc) - queue.STUCK_AFTER - timedelta(seconds=5)
            )
        )
        await db.commit()

    assert await queue.run_once() is True
    [event] = await _events()
    assert (event.status, event.attempts) == ("done", 2)
