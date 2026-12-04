"""Delivery fees: each business's prices by area, and the fee on each order

Revision ID: a3b5c7d9e1f4
Revises: f2a4b6c8d0e3
Create Date: 2026-12-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a3b5c7d9e1f4"
down_revision: Union[str, Sequence[str], None] = "f2a4b6c8d0e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("businesses", sa.Column("delivery_pricing", postgresql.JSONB(), nullable=True))
    op.add_column("payments", sa.Column("items_kobo", sa.Integer(), nullable=True))
    op.add_column("payments", sa.Column("delivery_fee_kobo", sa.Integer(), nullable=True))
    op.add_column("payments", sa.Column("delivery_area", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("payments", "delivery_area")
    op.drop_column("payments", "delivery_fee_kobo")
    op.drop_column("payments", "items_kobo")
    op.drop_column("businesses", "delivery_pricing")
