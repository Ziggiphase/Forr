"""Logs and error reports carry the IDs needed to find what went wrong (roadmap 13h)."""
import json
import logging

from fastapi.testclient import TestClient

from app.core import observability as obs
from app.main import app


def _record(msg="hello", **extra):
    record = logging.makeLogRecord({"name": "forr.test", "levelname": "ERROR", "levelno": 40, "msg": msg})
    record.__dict__.update(extra)
    return record


def test_json_lines_carry_the_current_ids_and_extras():
    with obs.log_context(business_id="b1", conversation_id=None):
        obs.set_conversation("c1")
        line = json.loads(obs.JsonFormatter().format(_record(component="groq")))
    assert line["message"] == "hello" and line["level"] == "ERROR"
    assert line["business_id"] == "b1" and line["conversation_id"] == "c1"
    assert line["component"] == "groq"


def test_ids_do_not_leak_into_the_next_message():
    with obs.log_context(business_id="b1", conversation_id=None):
        obs.set_conversation("c1")
    assert obs.current_ids() == {}


def test_every_api_call_gets_a_request_id():
    client = TestClient(app)
    made = client.get("/health").headers["X-Request-ID"]
    assert len(made) == 32
    assert client.get("/health", headers={"X-Request-ID": "abc-123"}).headers["X-Request-ID"] == "abc-123"
    # Junk (or something trying to inject into log lines) is replaced.
    assert client.get("/health", headers={"X-Request-ID": "a b\nc"}).headers["X-Request-ID"] != "a b\nc"


def test_sentry_events_are_tagged_for_alerts():
    with obs.log_context(request_id="r1", business_id="b1"):
        event = obs._tag_event({"extra": {"component": "groq"}}, None)
    assert event["tags"] == {"request_id": "r1", "business_id": "b1", "component": "groq"}


def test_ai_failures_are_logged_with_the_groq_tag(monkeypatch):
    # A handler on the module's own logger: other tests run Alembic, whose logging setup
    # switches off existing loggers, so the root-level caplog can't be relied on here.
    records = []
    handler = logging.Handler()
    handler.emit = records.append
    monkeypatch.setattr(obs.logger, "disabled", False)
    obs.logger.addHandler(handler)
    try:
        obs.report_ai_failure("Groq answered 503")
    finally:
        obs.logger.removeHandler(handler)
    assert records[-1].component == "groq" and records[-1].levelno == logging.ERROR
    assert "Groq answered 503" in records[-1].getMessage()
