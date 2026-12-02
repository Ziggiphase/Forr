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
from app.services.orders import recheck_open_payments
from app.services.queue import run_once

logger = logging.getLogger(__name__)

IDLE_SECONDS = 1.0
# How often open checkout payments are re-checked with Paystack, in case a webhook was missed.
PAYMENT_RECHECK_SECONDS = 300


async def run_worker(stop: asyncio.Event | None = None) -> None:
    logger.warning("Message worker started")
    next_payment_check = 0.0
    while not (stop and stop.is_set()):
        try:
            if time.monotonic() >= next_payment_check:
                next_payment_check = time.monotonic() + PAYMENT_RECHECK_SECONDS
                await recheck_open_payments()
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
