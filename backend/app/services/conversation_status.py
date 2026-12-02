"""Conversation statuses and the moves allowed between them (roadmap 13c).

Every status change goes through change_status(), so an impossible state (for example a chat
paused at the plan limit jumping to "waiting for feedback") is refused instead of saved. The
database also refuses unknown values (check constraint ck_conversations_status).
"""
from enum import StrEnum


class ConversationStatus(StrEnum):
    AI_HANDLING = "ai_handling"  # the agent answers
    NEEDS_HUMAN = "needs_human"  # handed to the owner (escalated, agent off, or the AI failed)
    MANUAL = "manual"  # the owner took over and is replying
    RESOLVED_PENDING_FEEDBACK = "resolved_pending_feedback"  # the agent closed it and asked for 👍/👎
    RESOLVED = "resolved"  # the owner closed it
    LIMIT_REACHED = "limit_reached"  # the plan's conversation limit paused the agent


S = ConversationStatus

ALLOWED: dict[ConversationStatus, frozenset[ConversationStatus]] = {
    S.AI_HANDLING: frozenset({S.NEEDS_HUMAN, S.MANUAL, S.RESOLVED_PENDING_FEEDBACK, S.RESOLVED, S.LIMIT_REACHED}),
    # The owner can hand any of these back to the agent, take over, or close them.
    S.NEEDS_HUMAN: frozenset({S.AI_HANDLING, S.MANUAL, S.RESOLVED}),
    S.MANUAL: frozenset({S.AI_HANDLING, S.NEEDS_HUMAN, S.RESOLVED}),
    # The customer answers the feedback prompt or asks something new: back to the agent.
    S.RESOLVED_PENDING_FEEDBACK: frozenset({S.AI_HANDLING, S.NEEDS_HUMAN, S.MANUAL, S.RESOLVED}),
    # The customer writes again after the owner closed it: a new question.
    S.RESOLVED: frozenset({S.AI_HANDLING, S.NEEDS_HUMAN, S.MANUAL}),
    # Upgrading resumes the agent; the owner can still reply or close it themselves.
    S.LIMIT_REACHED: frozenset({S.AI_HANDLING, S.NEEDS_HUMAN, S.MANUAL, S.RESOLVED}),
}

# What the owner can pick in the Inbox.
OWNER_CHOICES = frozenset({S.AI_HANDLING, S.NEEDS_HUMAN, S.MANUAL, S.RESOLVED})


class InvalidStatusChange(ValueError):
    pass


def can_change(current: str, new: str) -> bool:
    try:
        current_status, new_status = S(current), S(new)
    except ValueError:
        return False
    return current_status == new_status or new_status in ALLOWED[current_status]


def change_status(conversation, new: ConversationStatus | str) -> None:
    """Move a conversation to a new status, or raise InvalidStatusChange. Staying put is allowed."""
    if not can_change(conversation.status, new):
        raise InvalidStatusChange(f"A conversation can't go from {conversation.status} to {new}")
    conversation.status = S(new).value
