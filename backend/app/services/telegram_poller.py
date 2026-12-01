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
from app.services import queue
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
