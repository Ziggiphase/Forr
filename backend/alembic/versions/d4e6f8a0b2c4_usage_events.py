"""Token usage as one row per AI call (roadmap 13c)

Replaces businesses.total_tokens_used, a counter that two replies at the same moment could
overwrite. Each business's old total becomes one "backfill" row so nothing is lost.

Revision ID: d4e6f8a0b2c4
Revises: c3d5e7f9a1b2
Create Date: 2026-12-02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d4e6f8a0b2c4"
down_revision: Union[str, Sequence[str], None] = "c3d5e7f9a1b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "usage_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("message_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("messages.id", ondelete="SET NULL"), nullable=True),
        sa.Column("feature", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=True),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_usage_events_business_id", "usage_events", ["business_id"])
    op.create_index("ix_usage_events_conversation_id", "usage_events", ["conversation_id"])
    op.create_index("ix_usage_events_created_at", "usage_events", ["created_at"])
    op.execute(
        "INSERT INTO usage_events (id, business_id, feature, prompt_tokens, completion_tokens, total_tokens) "
        "SELECT gen_random_uuid(), id, 'backfill', 0, 0, total_tokens_used FROM businesses WHERE total_tokens_used > 0"
    )
    op.drop_column("businesses", "total_tokens_used")


def downgrade() -> None:
    op.add_column("businesses", sa.Column("total_tokens_used", sa.Integer(), nullable=False, server_default="0"))
    op.execute(
        "UPDATE businesses b SET total_tokens_used = u.n "
        "FROM (SELECT business_id, SUM(total_tokens) AS n FROM usage_events GROUP BY business_id) u WHERE u.business_id = b.id"
    )
    op.drop_table("usage_events")
