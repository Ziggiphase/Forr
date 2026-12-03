"""Delivery details at checkout: delivery or pickup, address, landmark and phone

Revision ID: d0e2f4a6b8c1
Revises: c9d1e3f5a7b0
Create Date: 2026-12-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d0e2f4a6b8c1"
down_revision: Union[str, Sequence[str], None] = "c9d1e3f5a7b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("payments", sa.Column("fulfilment", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("delivery_address", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("delivery_landmark", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("contact_phone", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("delivery_note", sa.String(), nullable=True))
    op.create_check_constraint("ck_payments_fulfilment", "payments", "fulfilment IS NULL OR fulfilment IN ('delivery', 'pickup')")


def downgrade() -> None:
    op.drop_constraint("ck_payments_fulfilment", "payments", type_="check")
    for column in ("delivery_note", "contact_phone", "delivery_landmark", "delivery_address", "fulfilment"):
        op.drop_column("payments", column)
