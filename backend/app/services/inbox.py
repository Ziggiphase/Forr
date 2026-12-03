import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.future import select

from app.core.observability import set_conversation
from app.database import async_session
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.notification import Notification
from app.services.agent import generate_agent_response
from app.services.channels import ChannelError, fetch_photo
from app.services.conversation_status import S, change_status
from app.services.media import PhotoError, photo_marker, store_photo, without_photos

logger = logging.getLogger(__name__)

# How many earlier messages the agent sees, so it can follow the conversation.
HISTORY_LIMIT = 20

FEEDBACK_PROMPT = "Was this helpful? Reply with 👍 or 👎"
FEEDBACK_THANKS = "Thank you for your feedback!"
FEEDBACK_SORRY = "We're sorry to hear that. A human will review this conversation."
ESCALATION_HOLDING = "Thanks for your patience. I've passed this to the team, and someone will reply here shortly."


def fallback_holding(business_name: str) -> str:
    """What the customer hears when the AI is unavailable (AI sheet fallback)."""
    return f"Thanks for your message! Someone from {business_name} will reply shortly."

_THUMBS_UP = {"👍", "+1", "yes", "helpful", "good"}
_THUMBS_DOWN = {"👎", "-1", "no", "not helpful", "bad"}


def parse_feedback(text: str) -> str | None:
    """'up' / 'down' if the customer is answering the 👍/👎 prompt, otherwise None."""
    cleaned = text.strip().lower()
    if cleaned in _THUMBS_UP:
        return "up"
    if cleaned in _THUMBS_DOWN:
        return "down"
    return None


def build_history(messages: list) -> list[dict]:
    """Turn stored messages (oldest first) into the chat format the model expects.
    Replies from the AI and from the owner both speak for the business."""
    history = []
    for m in messages:
        role = "user" if m.sender_type == "customer" else "assistant"
        # The model sees "(photo)" where a photo was, never the stored marker.
        text = without_photos(m.content)
        if text:
            history.append({"role": role, "content": text})
    return history


def photo_holding(business_name: str) -> str:
    """What the customer hears after sending a photo: the owner looks at photos, not the AI."""
    return f"Thanks for the photo! Someone from {business_name} will take a look and reply here shortly."


async def receive_photo(session, business: Business, channel: str, photo_ref: str, caption: str) -> str:
    """Download and keep a photo a customer sent; returns the message text to store
    ("[photo:<id>] caption"). A photo that can't be fetched is still recorded, so the owner knows."""
    try:
        raw = await fetch_photo(business, channel, photo_ref)
        media = store_photo(session, business.id, "customer", raw)
        return f"{photo_marker(media.id)} {caption}".strip()
    except (ChannelError, PhotoError) as e:
        logger.warning(f"Couldn't keep a photo a customer sent to business {business.id}: {e}")
        return f"(The customer sent a photo that couldn't be loaded.) {caption}".strip()


async def process_incoming_message(
    business_id: UUID,
    channel: str,
    customer_identifier: str,
    customer_name: str | None,
    content: str,
    photo_ref: str | None = None,
) -> str | None:
    """
    Saves an incoming customer message and, if the AI is handling the conversation,
    generates and saves its reply.
    A photo from the customer (photo_ref) is kept and the chat is handed to the owner: the AI
    doesn't look at pictures.
    Returns the reply to send to the customer, or None if nothing should be sent.
    """
    async with async_session() as session:
        business = await session.get(Business, business_id)
        if business is None:
            logger.error(f"Incoming message for unknown business {business_id}")
            return None

        # 1. Find or create the conversation (one per channel + customer)
        result = await session.execute(
            select(Conversation).where(
                Conversation.business_id == business_id,
                Conversation.channel == channel,
                Conversation.customer_identifier == customer_identifier,
            )
        )
        conversation = result.scalar_one_or_none()
        now = datetime.now(timezone.utc)

        if not conversation:
            conversation = Conversation(
                business_id=business_id,
                channel=channel,
                customer_identifier=customer_identifier,
                customer_name=customer_name,
                status=S.AI_HANDLING.value,
                last_activity_at=now,
                is_unread=True,
            )
            session.add(conversation)
            await session.commit()
            await session.refresh(conversation)

        set_conversation(conversation.id)  # log lines and errors from here on name the conversation

        if customer_name and conversation.customer_name != customer_name:
            conversation.customer_name = customer_name

        # Earlier messages, fetched before saving the new one, for the agent's context.
        history_result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .limit(HISTORY_LIMIT)
        )
        history = build_history(list(reversed(history_result.scalars().all())))

        # 2. Always save what the customer said, so the Inbox shows everything.
        if photo_ref:
            content = await receive_photo(session, business, channel, photo_ref, content)
        session.add(Message(conversation_id=conversation.id, sender_type="customer", content=content, created_at=now))
        conversation.last_activity_at = now
        conversation.is_unread = True
        await session.commit()

        def save_reply(text: str, tokens: int = 0) -> str:
            reply_time = datetime.now(timezone.utc)
            session.add(
                Message(
                    conversation_id=conversation.id,
                    sender_type="ai",
                    content=text,
                    created_at=reply_time,
                    response_time_ms=int((reply_time - now).total_seconds() * 1000),
                    tokens_used=tokens,
                )
            )
            conversation.last_activity_at = reply_time
            return text

        # 3. Answering the 👍/👎 prompt? Record it. Anything else is a new question.
        if conversation.status == S.RESOLVED_PENDING_FEEDBACK:
            feedback = parse_feedback(content)
            change_status(conversation, S.AI_HANDLING)
            if feedback:
                conversation.satisfaction = feedback
                reply = save_reply(FEEDBACK_THANKS if feedback == "up" else FEEDBACK_SORRY)
                await session.commit()
                return reply

        # The owner marked it resolved, and the customer has written again: it's a new question for the agent.
        if conversation.status == S.RESOLVED:
            change_status(conversation, S.AI_HANDLING)

        # 4. Agent Mode switched off for the whole business: hand over to the owner.
        if conversation.status == S.AI_HANDLING and not business.agent_enabled:
            change_status(conversation, S.NEEDS_HUMAN)
            await session.commit()
            return None

        if conversation.status != S.AI_HANDLING:
            # manual, needs_human or limit_reached: the owner answers, not the AI.
            await session.commit()
            return None

        # A photo ("do you have this?"): the owner identifies it, not the AI. Tell the customer
        # someone is looking, and the owner that a photo is waiting.
        if photo_ref:
            change_status(conversation, S.NEEDS_HUMAN)
            reply = save_reply(photo_holding(business.name))
            session.add(
                Notification(
                    user_id=business.owner_id,
                    title="A customer sent a photo",
                    message=f"{conversation.customer_name or 'A customer'} sent {business.name} a photo. Have a look and reply in the Inbox.",
                    link=f"/dashboard/businesses/{business.id}/inbox?conversation={conversation.id}",
                )
            )
            await session.commit()
            return reply

        # 5. Ask the AI
        try:
            ai_response, should_escalate, is_resolved, limit_reached, total_tokens = await generate_agent_response(
                business_id, content, conversation.id, conversation.customer_identifier, history=history
            )
        except Exception as e:
            # Fallback (Site Blueprint, AI sheet): the customer is told a person will reply,
            # the chat is flagged for the owner, and the owner is notified. Never silence.
            logger.error(f"Error generating AI response for business {business_id}: {e}")
            change_status(conversation, S.NEEDS_HUMAN)
            reply = save_reply(fallback_holding(business.name))
            session.add(
                Notification(
                    user_id=business.owner_id,
                    title="A customer is waiting for you",
                    message=f"The AI agent for {business.name} couldn't answer {conversation.customer_name or 'a customer'} just now, so the chat was handed to you.",
                    link=f"/dashboard/businesses/{business.id}/inbox?conversation={conversation.id}",
                )
            )
            await session.commit()
            return reply

        if limit_reached:
            change_status(conversation, S.LIMIT_REACHED)
        elif should_escalate:
            # Flag it for the owner, and tell the customer someone is coming instead of going silent.
            change_status(conversation, S.NEEDS_HUMAN)
            reply = save_reply(ESCALATION_HOLDING, total_tokens)
            await session.commit()
            return reply

        if is_resolved:
            change_status(conversation, S.RESOLVED_PENDING_FEEDBACK)
            ai_response = f"{ai_response}\n\n{FEEDBACK_PROMPT}" if ai_response else FEEDBACK_PROMPT

        if not ai_response:
            await session.commit()
            return None

        reply = save_reply(ai_response.strip(), total_tokens)
        await session.commit()
        return reply
