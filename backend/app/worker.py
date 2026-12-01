"""The message worker (roadmap 13b): takes queued messages, runs the agent, sends replies.

Runs inside the backend when WORKER_IN_PROCESS=true (the free-hosting default), or on its own:
    python -m app.worker
Several workers can run at once; the queue hands each message to exactly one of them.
"""
import asyncio
import logging
import sys

from app.services.queue import run_once

logger = logging.getLogger(__name__)

IDLE_SECONDS = 1.0


async def run_worker(stop: asyncio.Event | None = None) -> None:
    logger.warning("Message worker started")
    while not (stop and stop.is_set()):
        try:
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
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
