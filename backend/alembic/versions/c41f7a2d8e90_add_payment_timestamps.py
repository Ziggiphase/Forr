"""Add created_at and paid_at to payments

Payments had no timestamps, so the Overview could not count orders this month or
list recent orders. Rows that already exist get the migration time as created_at,
and paid_at stays empty for them.

Revision ID: c41f7a2d8e90
Revises: b3d9e1a7c5f2
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c41f7a2d8e90"
down_revision: Union[str, Sequence[str], None] = "b3d9e1a7c5f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.add_column("payments", sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("payments", "paid_at")
    op.drop_column("payments", "created_at")
