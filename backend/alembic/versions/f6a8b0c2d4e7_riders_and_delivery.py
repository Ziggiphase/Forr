"""Riders (per account) and delivery steps on orders

Revision ID: f6a8b0c2d4e7
Revises: e5f7a9b1c3d6
Create Date: 2026-12-02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f6a8b0c2d4e7"
down_revision: Union[str, Sequence[str], None] = "e5f7a9b1c3d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "riders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("phone", sa.String(), nullable=False),
        sa.Column("vehicle", sa.String(), nullable=True),
        sa.Column("plate_number", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_riders_owner_id", "riders", ["owner_id"])

    op.add_column("payments", sa.Column("delivery_status", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("rider_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("payments", sa.Column("rider", postgresql.JSONB(), nullable=True))
    op.add_column("payments", sa.Column("delivery_updated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("payments", sa.Column("received_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key("payments_rider_id_fkey", "payments", "riders", ["rider_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_payments_rider_id", "payments", ["rider_id"])
    op.create_check_constraint(
        "ck_payments_delivery_status", "payments",
        "delivery_status IS NULL OR delivery_status IN ('preparing', 'with_rider', 'delivered', 'received')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_payments_delivery_status", "payments", type_="check")
    op.drop_index("ix_payments_rider_id", table_name="payments")
    op.drop_constraint("payments_rider_id_fkey", "payments", type_="foreignkey")
    for col in ("received_at", "delivery_updated_at", "rider", "rider_id", "delivery_status"):
        op.drop_column("payments", col)
    op.drop_index("ix_riders_owner_id", table_name="riders")
    op.drop_table("riders")
