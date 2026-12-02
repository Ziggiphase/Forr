"""The incoming-message queue (roadmap 13b, docs/adr/0001-postgres-job-queue.md).

Webhooks call enqueue() and answer straight away; the worker calls run_once() in a loop.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.observability import log_context
from app.database import async_session
from app.models.business import Business
from app.models.inbound_event import InboundEvent
from app.services import inbox
from app.services.channels import ChannelError, IncomingMessage, send_text

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
RETRY_AFTER = timedelta(seconds=30)
# A worker that died mid-event leaves it "processing"; another worker takes it over after this.
STUCK_AFTER = timedelta(minutes=5)


async def enqueue(db: AsyncSession, business_id, message: IncomingMessage) -> bool:
    """Record a delivery. Returns False if this exact delivery was already recorded (a retry)."""
    stmt = (
        insert(InboundEvent)
        .values(
            business_id=business_id,
            channel=message.channel,
            external_id=message.external_id,
            customer_identifier=message.customer_identifier,
            customer_name=message.customer_name,
            content=message.content,
        )
        .on_conflict_do_nothing(constraint="uq_inbound_event_delivery")
        .returning(InboundEvent.id)
    )
    created = (await db.execute(stmt)).scalar_one_or_none()
    await db.commit()
    if created is None:
        logger.info(f"Ignored a repeated {message.channel} delivery {message.external_id}")
    return created is not None


async def _claim(db: AsyncSession) -> InboundEvent | None:
    now = datetime.now(timezone.utc)
    query = (
        select(InboundEvent)
        .where(
            or_(
                (InboundEvent.status == "pending") & (InboundEvent.available_at <= now),
                (InboundEvent.status == "processing") & (InboundEvent.claimed_at < now - STUCK_AFTER),
            )
        )
        .order_by(InboundEvent.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    event = (await db.execute(query)).scalar_one_or_none()
    if event:
        event.status = "processing"
        event.claimed_at = now
        event.attempts += 1
        await db.commit()
    return event


async def run_once() -> bool:
    """Handle one queued message. Returns False when the queue is empty."""
    async with async_session() as db:
        event = await _claim(db)
        if event is None:
            return False
        with log_context(business_id=event.business_id, conversation_id=None):
            return await _handle(db, event)


async def _handle(db: AsyncSession, event: InboundEvent) -> bool:
    """Run the agent for one claimed event and send its reply."""
    try:
        reply = await inbox.process_incoming_message(
            event.business_id, event.channel, event.customer_identifier, event.customer_name, event.content
        )
    except Exception as e:  # the message wasn't stored: safe to try again
        logger.exception(f"Handling inbound event {event.id} failed")
        event.last_error = str(e)[:1000]
        if event.attempts >= MAX_ATTEMPTS:
            event.status = "failed"
        else:
            event.status = "pending"
            event.available_at = datetime.now(timezone.utc) + RETRY_AFTER * event.attempts
        await db.commit()
        return True

    # The message and reply are saved now, so the event is done even if sending fails;
    # retrying would store the customer's message twice. The failure is kept for support.
    if reply:
        business = await db.get(Business, event.business_id)
        try:
            await send_text(business, event.channel, event.customer_identifier, reply)
        except ChannelError as e:
            event.last_error = f"Reply not delivered: {e}"
            logger.error(f"Reply for inbound event {event.id} not delivered: {e}")
    event.status = "done"
    event.processed_at = datetime.now(timezone.utc)
    await db.commit()
    return True
