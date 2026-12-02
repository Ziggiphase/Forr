"""Paystack's fee on each paid order (the business pays it; Forr takes no cut)

Revision ID: a7b9c1d3e5f8
Revises: f6a8b0c2d4e7
Create Date: 2026-12-02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7b9c1d3e5f8"
down_revision: Union[str, Sequence[str], None] = "f6a8b0c2d4e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Left empty for orders paid before this: they were split 98/2 and Forr paid the fee.
    op.add_column("payments", sa.Column("fee_kobo", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("payments", "fee_kobo")
