"""Conversation statuses: only known values (roadmap 13c)

The allowed values and moves live in app/services/conversation_status.py; this check stops
anything else reaching the table. Rows with an unknown status (there shouldn't be any) are
handed to the owner first, so the constraint can be added.

Revision ID: c3d5e7f9a1b2
Revises: b7e9a1c3d5f8
Create Date: 2026-12-02
"""
from typing import Sequence, Union

from alembic import op

revision: str = "c3d5e7f9a1b2"
down_revision: Union[str, Sequence[str], None] = "b7e9a1c3d5f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Kept here, not imported: a migration must keep working if the app's list changes later.
STATUSES = ("ai_handling", "needs_human", "manual", "resolved_pending_feedback", "resolved", "limit_reached")
VALUES = ", ".join(f"'{s}'" for s in STATUSES)


def upgrade() -> None:
    op.execute(f"UPDATE conversations SET status = 'needs_human' WHERE status NOT IN ({VALUES})")
    op.create_check_constraint("ck_conversations_status", "conversations", f"status IN ({VALUES})")


def downgrade() -> None:
    op.drop_constraint("ck_conversations_status", "conversations", type_="check")
