"""Automatic dispatch: delivery offers to riders, the owner's setting, fair turns

Revision ID: f2a4b6c8d0e3
Revises: e1f3a5b7c9d2
Create Date: 2026-12-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f2a4b6c8d0e3"
down_revision: Union[str, Sequence[str], None] = "e1f3a5b7c9d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "delivery_offers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("payment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("payments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("riders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("telegram_message_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'declined', 'expired', 'cancelled')", name="ck_delivery_offers_status"),
    )
    op.create_index("ix_delivery_offers_payment_id", "delivery_offers", ["payment_id"])
    op.create_index("ix_delivery_offers_rider_id", "delivery_offers", ["rider_id"])
    op.create_index("uq_delivery_offers_one_pending", "delivery_offers", ["payment_id"], unique=True, postgresql_where=sa.text("status = 'pending'"))
    op.add_column("riders", sa.Column("last_job_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("riders", sa.Column("missed_offers", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("auto_dispatch", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("payments", sa.Column("awaiting_rider_since", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("payments", "awaiting_rider_since")
    op.drop_column("users", "auto_dispatch")
    op.drop_column("riders", "missed_offers")
    op.drop_column("riders", "last_job_at")
    op.drop_table("delivery_offers")
