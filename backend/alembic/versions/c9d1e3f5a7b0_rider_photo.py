"""Rider photos, shown on the rider card customers open from their chat

Revision ID: c9d1e3f5a7b0
Revises: b8c0d2e4f6a9
Create Date: 2026-12-03
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c9d1e3f5a7b0"
down_revision: Union[str, Sequence[str], None] = "b8c0d2e4f6a9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Riders belong to the account, not to one business, so their photos do too.
    op.alter_column("media", "business_id", nullable=True)
    op.add_column("media", sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True))
    op.create_index("ix_media_owner_id", "media", ["owner_id"])
    op.drop_constraint("ck_media_kind", "media", type_="check")
    op.create_check_constraint("ck_media_kind", "media", "kind IN ('product', 'customer', 'rider')")
    op.create_check_constraint("ck_media_has_owner", "media", "business_id IS NOT NULL OR owner_id IS NOT NULL")
    op.add_column("riders", sa.Column("photo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("media.id", ondelete="SET NULL"), nullable=True))


def downgrade() -> None:
    op.drop_column("riders", "photo_id")
    op.execute("DELETE FROM media WHERE kind = 'rider'")
    op.drop_constraint("ck_media_has_owner", "media", type_="check")
    op.drop_constraint("ck_media_kind", "media", type_="check")
    op.create_check_constraint("ck_media_kind", "media", "kind IN ('product', 'customer')")
    op.drop_index("ix_media_owner_id", table_name="media")
    op.drop_column("media", "owner_id")
    op.alter_column("media", "business_id", nullable=False)
