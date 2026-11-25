from types import SimpleNamespace

from app.services.inbox import build_history, parse_feedback


def test_parse_feedback():
    assert parse_feedback(" 👍 ") == "up"
    assert parse_feedback("Helpful") == "up"
    assert parse_feedback("👎") == "down"
    assert parse_feedback("do you deliver to Ibadan?") is None


def test_history_maps_senders_to_roles():
    msgs = [
        SimpleNamespace(sender_type="customer", content="hi"),
        SimpleNamespace(sender_type="ai", content="hello!"),
        SimpleNamespace(sender_type="human", content="Owner here"),
        SimpleNamespace(sender_type="customer", content=""),
    ]
    assert build_history(msgs) == [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello!"},
        {"role": "assistant", "content": "Owner here"},
    ]
