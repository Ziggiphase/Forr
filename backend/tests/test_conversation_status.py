"""Conversation status rules (roadmap 13c). No database needed."""
from types import SimpleNamespace

import pytest

from app.services.conversation_status import ALLOWED, OWNER_CHOICES, InvalidStatusChange, S, can_change, change_status


def _conv(status):
    return SimpleNamespace(status=status)


def test_a_paused_chat_cannot_jump_to_waiting_for_feedback():
    """The roadmap's example of an illegal move."""
    conversation = _conv("limit_reached")
    with pytest.raises(InvalidStatusChange):
        change_status(conversation, S.RESOLVED_PENDING_FEEDBACK)
    assert conversation.status == "limit_reached"  # unchanged


@pytest.mark.parametrize(
    "start, end",
    [
        ("ai_handling", "needs_human"),  # escalated
        ("ai_handling", "resolved_pending_feedback"),  # agent closed it
        ("ai_handling", "limit_reached"),
        ("resolved_pending_feedback", "ai_handling"),  # customer answered the 👍/👎 prompt
        ("resolved", "ai_handling"),  # customer wrote again after the owner closed it
        ("limit_reached", "ai_handling"),  # upgraded
        ("needs_human", "manual"),  # owner took over
        ("manual", "ai_handling"),  # owner handed back
    ],
)
def test_the_everyday_moves_are_allowed(start, end):
    conversation = _conv(start)
    change_status(conversation, end)
    assert conversation.status == end


def test_only_the_agent_can_close_a_chat_with_a_feedback_prompt():
    for start in S:
        if start != S.AI_HANDLING:
            assert not can_change(start, S.RESOLVED_PENDING_FEEDBACK) or start == S.RESOLVED_PENDING_FEEDBACK


def test_unknown_statuses_are_refused():
    with pytest.raises(InvalidStatusChange):
        change_status(_conv("ai_handling"), "archived")
    with pytest.raises(InvalidStatusChange):
        change_status(_conv("archived"), "ai_handling")


def test_staying_put_is_fine_and_every_status_has_rules():
    for status in S:
        assert can_change(status, status)
        assert status in ALLOWED
    assert OWNER_CHOICES <= set(S)
