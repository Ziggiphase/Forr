"""Rider bot: invite codes, riders' Telegram chats and availability, sign-ups in progress

Revision ID: e1f3a5b7c9d2
Revises: d0e2f4a6b8c1
Create Date: 2026-12-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e1f3a5b7c9d2"
down_revision: Union[str, Sequence[str], None] = "d0e2f4a6b8c1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("rider_invite_code", sa.String(), nullable=True))
    op.create_unique_constraint("uq_users_rider_invite_code", "users", ["rider_invite_code"])

    op.add_column("riders", sa.Column("telegram_chat_id", sa.String(), nullable=True))
    op.add_column("riders", sa.Column("status", sa.String(), nullable=False, server_default="offline"))
    op.add_column("riders", sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_riders_telegram_chat_id", "riders", ["telegram_chat_id"])
    op.create_unique_constraint("uq_riders_owner_chat", "riders", ["owner_id", "telegram_chat_id"])
    op.create_check_constraint("ck_riders_status", "riders", "status IN ('offline', 'available')")

    op.create_table(
        "rider_signups",
        sa.Column("chat_id", sa.String(), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step", sa.String(), nullable=False),
        sa.Column("draft", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("rider_signups")
    op.drop_constraint("ck_riders_status", "riders", type_="check")
    op.drop_constraint("uq_riders_owner_chat", "riders", type_="unique")
    op.drop_index("ix_riders_telegram_chat_id", table_name="riders")
    op.drop_column("riders", "status_changed_at")
    op.drop_column("riders", "status")
    op.drop_column("riders", "telegram_chat_id")
    op.drop_constraint("uq_users_rider_invite_code", "users", type_="unique")
    op.drop_column("users", "rider_invite_code")
