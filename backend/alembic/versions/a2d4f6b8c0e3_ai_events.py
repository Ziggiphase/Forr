"""AI measures: test-chat messages and ratings, and file-import corrections

One row per event (Site Blueprint, AI sheet, "Measure"):
  agent_test        - a Test-your-agent message (also counts toward the daily cap)
  agent_test_rating - 👍/👎 on a test reply, with the question and answer
  file_import       - rows read by the AI vs. rows the owner fixed or removed before importing

Revision ID: a2d4f6b8c0e3
Revises: f1c3e5a7b9d2
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a2d4f6b8c0e3"
down_revision: Union[str, Sequence[str], None] = "f1c3e5a7b9d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("feature", sa.String(), nullable=False, index=True),
        sa.Column("rating", sa.String(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_events")
