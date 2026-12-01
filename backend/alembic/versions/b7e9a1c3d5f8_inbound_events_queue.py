"""Incoming-message queue and Telegram bot usernames (roadmap 13b)

inbound_events: every message a channel delivers, recorded before any work is done. The
unique key (business, channel, external_id) turns a repeated delivery into a no-op; the worker
claims pending rows with FOR UPDATE SKIP LOCKED (docs/adr/0001-postgres-job-queue.md).
businesses.telegram_bot_username: shown on Channels and used for "Back to chat" links.

Revision ID: b7e9a1c3d5f8
Revises: a2d4f6b8c0e3
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b7e9a1c3d5f8"
down_revision: Union[str, Sequence[str], None] = "a2d4f6b8c0e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inbound_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("external_id", sa.String(), nullable=False),
        sa.Column("customer_identifier", sa.String(), nullable=False),
        sa.Column("customer_name", sa.String(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("business_id", "channel", "external_id", name="uq_inbound_event_delivery"),
    )
    op.create_index("ix_inbound_events_status_available", "inbound_events", ["status", "available_at"])
    op.add_column("businesses", sa.Column("telegram_bot_username", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("businesses", "telegram_bot_username")
    op.drop_index("ix_inbound_events_status_available", table_name="inbound_events")
    op.drop_table("inbound_events")
