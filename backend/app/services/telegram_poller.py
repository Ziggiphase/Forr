"""Telegram polling, for local development only (roadmap 13a).

When the backend has no public address (PUBLIC_BASE_URL unset), Telegram can't call a webhook,
so this reads each bot's updates with getUpdates and queues them, exactly like the webhook does.
In production PUBLIC_BASE_URL is set, bots use webhooks, and this doesn't run.
"""
import asyncio
import logging

import httpx
from sqlalchemy.future import select

from app.core.encryption import decrypt_token
from app.database import async_session
from app.models.business import Business
from app.services import queue, rider_bot
from app.services.channels import TELEGRAM_API, parse_telegram_update

logger = logging.getLogger(__name__)

next_offset: dict = {}


async def poll_telegram() -> None:
    logger.warning("Telegram polling started (local development: no PUBLIC_BASE_URL)")
    async with httpx.AsyncClient(timeout=10.0) as client:
        while True:
            try:
                async with async_session() as db:
                    businesses = (await db.execute(select(Business).where(Business.encrypted_telegram_token.is_not(None)))).scalars().all()
                    for business in businesses:
                        token = decrypt_token(business.encrypted_telegram_token)
                        try:
                            res = await client.get(f"{TELEGRAM_API}/bot{token}/getUpdates", params={"offset": next_offset.get(business.id, 0), "timeout": 2})
                            data = res.json() if res.status_code == 200 else {}
                        except (httpx.HTTPError, ValueError) as e:
                            logger.error(f"Polling Telegram for business {business.id} failed: {e}")
                            continue
                        for update in data.get("result") or []:
                            next_offset[business.id] = update["update_id"] + 1
                            message = parse_telegram_update(update)
                            if message:
                                # Duplicates (e.g. after a restart) are ignored by the queue's unique key.
                                await queue.enqueue(db, business.id, message)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Telegram poller loop error")
            await asyncio.sleep(3)


async def poll_rider_bot() -> None:
    """The Forr Riders bot, locally. This removes the bot's webhook, so use a separate test bot
    here, not the live one (the live backend sets its webhook again when it restarts)."""
    logger.warning("Rider bot polling started (local development: no PUBLIC_BASE_URL)")
    offset = 0
    try:
        await rider_bot.call("deleteWebhook")
    except rider_bot.RiderBotError:
        logger.exception("Couldn't remove the rider bot's webhook")
    while True:
        try:
            updates = await rider_bot.call("getUpdates", {"offset": offset, "timeout": 20, "allowed_updates": ["message", "callback_query"]}, timeout=30.0)
            for update in updates or []:
                offset = update["update_id"] + 1
                async with async_session() as db:
                    try:
                        await rider_bot.handle_update(db, update)
                    except Exception:
                        await db.rollback()
                        logger.exception("Rider bot update failed")
        except asyncio.CancelledError:
            break
        except rider_bot.RiderBotError:
            logger.exception("Polling the rider bot failed")
            await asyncio.sleep(5)
