"""Logs and error reporting (roadmap 13h).

- Every log line carries the request ID (one per API call) and, while a customer message is being
  handled, the business and conversation IDs. On the live site lines are JSON, so Render's log
  search can filter by any of them; locally they stay readable text.
- With SENTRY_DSN set, errors (raised, or logged at ERROR) go to Sentry tagged with the same IDs.
  AI failures are also tagged component=groq so an alert can watch for them (docs/monitoring.md).
"""
import json
import logging
import sys
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone

from app.config import settings

logger = logging.getLogger(__name__)

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
business_id: ContextVar[str | None] = ContextVar("business_id", default=None)
conversation_id: ContextVar[str | None] = ContextVar("conversation_id", default=None)

_IDS = {"request_id": request_id, "business_id": business_id, "conversation_id": conversation_id}

# Attributes every LogRecord has; anything else was passed with extra={...}.
_STANDARD = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime", "taskName"}


def current_ids() -> dict[str, str]:
    return {name: value for name, var in _IDS.items() if (value := var.get())}


@contextmanager
def log_context(**ids):
    """Attach IDs (business_id, conversation_id, request_id) to every log line and Sentry error
    inside the block, then restore whatever was there before, including IDs set with
    set_conversation() inside it. Passing None clears an ID for the block."""
    tokens = [(_IDS[name], _IDS[name].set(None if value is None else str(value))) for name, value in ids.items()]
    try:
        yield
    finally:
        for var, token in reversed(tokens):
            var.reset(token)


def set_conversation(conv_id) -> None:
    """Tag the rest of the current log_context block with a conversation (once it's known)."""
    conversation_id.set(str(conv_id))


def new_request_id(incoming: str | None) -> str:
    """Keep the caller's X-Request-ID if it looks sane (so a trace can cross services), else make one."""
    if incoming and len(incoming) <= 64 and incoming.replace("-", "").isalnum():
        return incoming
    return uuid.uuid4().hex


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **current_ids(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD and key not in line:
                line[key] = value if isinstance(value, (str, int, float, bool, type(None))) else str(value)
        if record.exc_info:
            line["exception"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False)


class TextFormatter(logging.Formatter):
    """Local development: plain lines, with the IDs at the end when there are any."""

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        ids = " ".join(f"{k}={v}" for k, v in current_ids().items())
        return f"{text}  [{ids}]" if ids else text


def setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if settings.LOG_JSON else TextFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(settings.LOG_LEVEL.upper())
    # Uvicorn's own loggers go through the same handler instead of their own format.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(name).handlers[:] = []
        logging.getLogger(name).propagate = True
    # SQLAlchemy echo floods the logs; keep it to warnings.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def _tag_event(event, hint):
    """Sentry before_send: tag errors with the current IDs and any component given in extra."""
    tags = event.setdefault("tags", {})
    for name, value in current_ids().items():
        tags.setdefault(name, value)
    component = (event.get("extra") or {}).get("component")
    if component:
        tags["component"] = component
    return event


def setup_sentry() -> bool:
    if not settings.SENTRY_DSN:
        return False
    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.SENTRY_ENVIRONMENT,
        release=settings.SENTRY_RELEASE,
        # Customers' messages and owners' emails stay out of Sentry.
        send_default_pii=False,
        # Stack-frame variables can hold a customer's message text: leave them out.
        include_local_variables=False,
        # Request bodies hold messages, passwords and bank details.
        max_request_body_size="never",
        # Errors only for now; performance tracing uses up the free quota fast.
        traces_sample_rate=0.0,
        before_send=_tag_event,
    )
    logger.info("Sentry error reporting is on")
    return True


def report_ai_failure(reason: str) -> None:
    """Log (and so send to Sentry) one failed AI call, tagged for the 'Groq is failing' alert."""
    # A fixed message template, so Sentry groups every AI failure into one issue whose event
    # count the "Groq is failing" alert can watch (docs/monitoring.md).
    logger.error("AI call failed: %s", reason, extra={"component": "groq"})
