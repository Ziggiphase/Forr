"""Test your agent (Site Blueprint, AI sheet #3) and the AI measures it and file import save.

The owner chats with their own agent: same instructions, products and facts as the real one,
reply streamed. Nothing real happens: no checkout link or order is created, no chat is handed
over, nothing counts toward the plan's conversation limit. Capped per business per day.
"""
import json
import logging
from datetime import datetime, timezone
from typing import AsyncIterator, Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.config import settings
from app.database import get_db
from app.models.ai_event import AiEvent
from app.models.business import Business
from app.models.product import Product
from app.models.user import User
from app.services.agent import AgentUnavailable, build_agent_payload
from app.services.checkout import CheckoutError, build_ref_map, format_naira, order_total_kobo, price_order

logger = logging.getLogger(__name__)

router = APIRouter()

DAILY_TEST_LIMIT = 100
UNAVAILABLE = "The agent is unavailable right now."


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=4000)


class TestMessage(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=40)


async def _own_business(db: AsyncSession, business_id: UUID, user: User) -> Business:
    business = await db.get(Business, business_id)
    if not business or business.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Business not found")
    return business


async def stream_groq(payload: dict) -> AsyncIterator[dict]:
    """Yield the 'delta' of each streamed chunk from Groq (text and tool-call pieces)."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        async with client.stream(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
            json={**payload, "stream": True},
        ) as res:
            if res.status_code != 200:
                raise AgentUnavailable(f"Groq answered {res.status_code}")
            async for line in res.aiter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                chunk = json.loads(line[len("data: "):])
                choices = chunk.get("choices") or []
                if choices:
                    yield choices[0].get("delta") or {}


def describe_tool(name: str, arguments: str, products) -> str:
    """Say what the real agent would have done, without doing it."""
    if name == "escalate_to_human":
        return "[Test] Would hand this chat to you: the answer isn't in your products or answers. The customer would be told someone will reply shortly."
    if name == "mark_resolved":
        return "[Test] Would mark the chat resolved and ask the customer for a thumbs up or down."
    if name == "generate_payment_link":
        try:
            lines = price_order(json.loads(arguments or "{}").get("items", []), build_ref_map(products))
        except (CheckoutError, json.JSONDecodeError):
            return "[Test] Would ask the customer to confirm which product and how many."
        items = ", ".join(f"{line.quantity} × {line.name}" for line in lines)
        return f"[Test] Would send a checkout link for {format_naira(order_total_kobo(lines))}: {items}."
    return ""


@router.post("/businesses/{business_id}/agent/test")
async def test_agent(
    business_id: UUID,
    body: TestMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    business = await _own_business(db, business_id, current_user)

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    used = (
        await db.execute(
            select(func.count(AiEvent.id)).where(AiEvent.business_id == business.id, AiEvent.feature == "agent_test", AiEvent.created_at >= today)
        )
    ).scalar() or 0
    if used >= DAILY_TEST_LIMIT:
        raise HTTPException(status_code=429, detail=f"You've used today's {DAILY_TEST_LIMIT} test messages. Try again tomorrow.")
    if not settings.GROQ_API_KEY:
        raise HTTPException(status_code=503, detail=UNAVAILABLE)

    products = (await db.execute(select(Product).where(Product.business_id == business.id, Product.status == "active"))).scalars().all()
    payload = build_agent_payload(business, products, [t.model_dump() for t in body.history[-20:]], body.message)
    db.add(AiEvent(business_id=business.id, feature="agent_test"))
    await db.commit()

    async def reply() -> AsyncIterator[str]:
        tool = {"name": "", "arguments": ""}
        wrote = False
        try:
            async for delta in stream_groq(payload):
                if delta.get("content"):
                    wrote = True
                    yield delta["content"]
                for call in delta.get("tool_calls") or []:
                    fn = call.get("function") or {}
                    tool["name"] = tool["name"] or fn.get("name") or ""
                    tool["arguments"] += fn.get("arguments") or ""
        except (AgentUnavailable, httpx.HTTPError, json.JSONDecodeError):
            logger.exception("Test-your-agent call failed")
            yield ("\n\n" if wrote else "") + UNAVAILABLE
            return
        if tool["name"]:
            yield ("\n\n" if wrote else "") + describe_tool(tool["name"], tool["arguments"], products)
        elif not wrote:
            yield "(No reply.)"

    return StreamingResponse(reply(), media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


class TestRating(BaseModel):
    rating: Literal["up", "down"]
    message: str = Field(..., max_length=2000)
    reply: str = Field(..., max_length=8000)


@router.post("/businesses/{business_id}/agent/test/rating", status_code=201)
async def rate_test_reply(
    business_id: UUID,
    body: TestRating,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Thumbs up/down on a test reply, saved with the question and answer (AI sheet measure)."""
    business = await _own_business(db, business_id, current_user)
    db.add(AiEvent(business_id=business.id, feature="agent_test_rating", rating=body.rating, details={"message": body.message, "reply": body.reply}))
    await db.commit()
    return {"msg": "Thanks"}


class ImportStats(BaseModel):
    file_type: str = Field(..., max_length=10)
    rows_read: int = Field(..., ge=0)
    rows_imported: int = Field(..., ge=0)
    rows_edited: int = Field(..., ge=0)
    rows_removed: int = Field(..., ge=0)


@router.post("/businesses/{business_id}/products/import-stats", status_code=201)
async def record_import_stats(
    business_id: UUID,
    body: ImportStats,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """How much the owner had to fix after the file reader (AI sheet #2 measure)."""
    business = await _own_business(db, business_id, current_user)
    db.add(AiEvent(business_id=business.id, feature="file_import", details=body.model_dump()))
    await db.commit()
    return {"msg": "Recorded"}
