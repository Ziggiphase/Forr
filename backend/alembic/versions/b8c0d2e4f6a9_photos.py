"""Photos: product photos the agent sends, and photos customers send

Revision ID: b8c0d2e4f6a9
Revises: a7b9c1d3e5f8
Create Date: 2026-12-03
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b8c0d2e4f6a9"
down_revision: Union[str, Sequence[str], None] = "a7b9c1d3e5f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "media",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("kind IN ('product', 'customer')", name="ck_media_kind"),
    )
    op.create_index("ix_media_business_id", "media", ["business_id"])
    op.add_column("products", sa.Column("photo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("media.id", ondelete="SET NULL"), nullable=True))
    op.add_column("inbound_events", sa.Column("photo_ref", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("inbound_events", "photo_ref")
    op.drop_column("products", "photo_id")
    op.drop_index("ix_media_business_id", table_name="media")
    op.drop_table("media")
