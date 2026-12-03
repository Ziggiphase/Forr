import sys
import asyncio
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import settings
from app.core.observability import log_context, new_request_id, setup_logging, setup_sentry
from app.services import rider_bot
from app.services.telegram_poller import poll_rider_bot, poll_telegram
from app.worker import run_worker
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.businesses import router as businesses_router
from app.api.products import router as products_router
from app.api.webhooks import router as webhooks_router
from app.api.inbox import router as inbox_router
from app.api.analytics import router as analytics_router
from app.api.billing import router as billing_router
from app.api.notifications import router as notifications_router
from app.api.search import router as search_router
from app.api.contact import router as contact_router
from app.api.overview import router as overview_router
from app.api.orders import router as orders_router
from app.api.pay import router as pay_router
from app.api.riders import router as riders_router
from app.api.agent_test import router as agent_test_router
from app.api.admin import router as admin_router
from app.api.media import router as media_router

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Before the app is built, so Sentry's FastAPI integration hooks in and startup is logged.
setup_logging()
setup_sentry()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # The database schema is managed only by Alembic: run `alembic upgrade head` before starting.
    tasks = []
    if settings.WORKER_IN_PROCESS:
        tasks.append(asyncio.create_task(run_worker()))
    if not settings.PUBLIC_BASE_URL:
        # No public address, so Telegram can't reach a webhook: read updates by polling instead.
        tasks.append(asyncio.create_task(poll_telegram()))
        if rider_bot.enabled():
            tasks.append(asyncio.create_task(poll_rider_bot()))
    else:
        await rider_bot.point_webhook()
    yield
    for task in tasks:
        task.cancel()

app = FastAPI(
    title="Forr API",
    description="AI-powered business communication platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_ids(request: Request, call_next):
    """Give every API call an ID that appears in its log lines, its Sentry errors and the
    X-Request-ID response header (so a user's 'something went wrong' can be found in the logs)."""
    rid = new_request_id(request.headers.get("x-request-id"))
    with log_context(request_id=rid):
        response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(businesses_router, prefix="/api/v1/businesses", tags=["businesses"])
app.include_router(products_router, prefix="/api/v1/businesses", tags=["products"])
app.include_router(webhooks_router, prefix="/api/v1/webhooks", tags=["webhooks"])
app.include_router(inbox_router, prefix="/api/v1", tags=["inbox"])
app.include_router(analytics_router, prefix="/api/v1", tags=["analytics"])
app.include_router(billing_router, prefix="/api/v1", tags=["billing"])
app.include_router(notifications_router, prefix="/api/v1/notifications", tags=["notifications"])
app.include_router(search_router, prefix="/api/v1/search", tags=["search"])
app.include_router(contact_router, prefix="/api/v1/contact", tags=["contact"])
app.include_router(overview_router, prefix="/api/v1", tags=["overview"])
app.include_router(orders_router, prefix="/api/v1", tags=["orders"])
app.include_router(pay_router, prefix="/api/v1", tags=["checkout"])
app.include_router(riders_router, prefix="/api/v1", tags=["riders"])
app.include_router(agent_test_router, prefix="/api/v1", tags=["ai"])
app.include_router(admin_router, prefix="/api/v1", tags=["admin"])
app.include_router(media_router, prefix="/api/v1", tags=["media"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/v1/health")
async def api_health_check():
    """API v1 health check endpoint."""
    return {"status": "ok", "version": "0.1.0"}
