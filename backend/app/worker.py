"""The message worker (roadmap 13b): takes queued messages, runs the agent, sends replies.

Runs inside the backend when WORKER_IN_PROCESS=true (the free-hosting default), or on its own:
    python -m app.worker
Several workers can run at once; the queue hands each message to exactly one of them.
"""
import asyncio
import logging
import sys
import time

from app.core.observability import setup_logging, setup_sentry
from app.database import async_session
from app.services.dispatch import expire_offers, offer_waiting
from app.services.orders import recheck_open_payments
from app.services.queue import run_once

logger = logging.getLogger(__name__)

IDLE_SECONDS = 1.0
# How often open checkout payments are re-checked with Paystack, in case a webhook was missed.
PAYMENT_RECHECK_SECONDS = 300
# How often delivery offers nobody answered move on, and waiting orders are offered again.
DISPATCH_SECONDS = 20


async def run_dispatch() -> None:
    async with async_session() as db:
        await expire_offers(db)
        await offer_waiting(db)


async def run_worker(stop: asyncio.Event | None = None) -> None:
    logger.warning("Message worker started")
    next_payment_check = 0.0
    next_dispatch = 0.0
    while not (stop and stop.is_set()):
        try:
            if time.monotonic() >= next_payment_check:
                next_payment_check = time.monotonic() + PAYMENT_RECHECK_SECONDS
                await recheck_open_payments()
            if time.monotonic() >= next_dispatch:
                next_dispatch = time.monotonic() + DISPATCH_SECONDS
                try:
                    await run_dispatch()
                except Exception:
                    logger.exception("Dispatch check failed")
            if not await run_once():
                await asyncio.sleep(IDLE_SECONDS)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Never let one bad message (or a database blip) stop the worker.
            logger.exception("Worker loop error")
            await asyncio.sleep(IDLE_SECONDS * 5)


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    setup_logging()
    setup_sentry()
    asyncio.run(run_worker())
