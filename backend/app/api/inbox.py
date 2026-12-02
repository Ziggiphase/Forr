from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID
from datetime import datetime, timezone

from app.database import get_db
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.business import Business
from app.schemas.inbox import ConversationRead, MessageRead, MessageCreate, ConversationStatusUpdate
from app.api.deps import get_owned_business, get_owned_conversation
from app.services.conversation_status import OWNER_CHOICES, InvalidStatusChange, change_status
from app.services import channels
from app.services.channels import ChannelError, ChannelNotReady

router = APIRouter()

@router.get("/businesses/{business_id}/conversations", response_model=list[ConversationRead])
async def read_conversations(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business),
):
        
    query = select(Conversation).where(Conversation.business_id == business_id).order_by(Conversation.last_activity_at.desc())
    conversations = (await db.execute(query)).scalars().all()

    # The newest message of each conversation, for the preview line in the Inbox list (one query).
    latest = {}
    if conversations:
        rows = await db.execute(
            select(Message)
            .where(Message.conversation_id.in_([c.id for c in conversations]))
            .order_by(Message.conversation_id, Message.created_at.desc())
            .distinct(Message.conversation_id)
        )
        latest = {m.conversation_id: m for m in rows.scalars().all()}

    return [
        ConversationRead.model_validate(c).model_copy(
            update={
                "last_message": latest[c.id].content if c.id in latest else None,
                "last_sender": latest[c.id].sender_type if c.id in latest else None,
            }
        )
        for c in conversations
    ]

@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
async def read_messages(
    db: AsyncSession = Depends(get_db),
    conversation: Conversation = Depends(get_owned_conversation),
):
    query = select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at.asc())
    result = await db.execute(query)
    return result.scalars().all()

@router.put("/conversations/{conversation_id}/read")
async def mark_conversation_read(
    db: AsyncSession = Depends(get_db),
    conversation: Conversation = Depends(get_owned_conversation),
):
    conversation.is_unread = False
    await db.commit()
    return {"status": "ok"}

@router.post("/conversations/{conversation_id}/messages", response_model=MessageRead)
async def send_manual_message(
    message_in: MessageCreate,
    db: AsyncSession = Depends(get_db),
    conversation: Conversation = Depends(get_owned_conversation),
):
    business = await db.get(Business, conversation.business_id)  # already loaded by the ownership check

    content = message_in.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message content cannot be empty")

    # Only a message the channel accepted is saved, so the Inbox never shows an unsent reply as sent.
    try:
        await channels.send_text(business, conversation.channel, conversation.customer_identifier, content)
    except ChannelNotReady as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ChannelError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # Get last message to calculate response time
    last_msg_res = await db.execute(
        select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at.desc()).limit(1)
    )
    last_msg = last_msg_res.scalar_one_or_none()
    
    now = datetime.now(timezone.utc)
    response_time_ms = None
    if last_msg and last_msg.sender_type == "customer":
        response_time_ms = int((now - last_msg.created_at.replace(tzinfo=timezone.utc)).total_seconds() * 1000)

    new_message = Message(
        conversation_id=conversation.id,
        sender_type="human",
        content=content,
        created_at=now,
        response_time_ms=response_time_ms
    )
    db.add(new_message)
    
    conversation.last_activity_at = now
    
    await db.commit()
    await db.refresh(new_message)
    
    return new_message

@router.put("/conversations/{conversation_id}/status")
async def update_conversation_status(
    status_update: ConversationStatusUpdate,
    db: AsyncSession = Depends(get_db),
    conversation: Conversation = Depends(get_owned_conversation),
):
    # resolved = the owner closed it; it reopens for the agent when the customer writes again.
    if status_update.status not in OWNER_CHOICES:
        raise HTTPException(status_code=400, detail="Invalid status")
    try:
        change_status(conversation, status_update.status)
    except InvalidStatusChange as e:
        raise HTTPException(status_code=409, detail=str(e))
    await db.commit()
    return {"status": "ok", "new_status": conversation.status}
