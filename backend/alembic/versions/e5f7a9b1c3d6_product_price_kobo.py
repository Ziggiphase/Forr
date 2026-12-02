"""Product prices in whole kobo (roadmap 13c)

products.price was naira as a float (8500.0). It becomes products.price_kobo, an integer
(850000), so totals and Paystack amounts are exact. Existing prices are converted with
rounding to the nearest kobo, so every price shows exactly as before.

Revision ID: e5f7a9b1c3d6
Revises: d4e6f8a0b2c4
Create Date: 2026-12-02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5f7a9b1c3d6"
down_revision: Union[str, Sequence[str], None] = "d4e6f8a0b2c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("products", sa.Column("price_kobo", sa.Integer(), nullable=True))
    op.execute("UPDATE products SET price_kobo = ROUND(price::numeric * 100)::integer")
    op.alter_column("products", "price_kobo", nullable=False)
    op.drop_column("products", "price")


def downgrade() -> None:
    op.add_column("products", sa.Column("price", sa.Float(), nullable=True))
    op.execute("UPDATE products SET price = price_kobo / 100.0")
    op.alter_column("products", "price", nullable=False)
    op.drop_column("products", "price_kobo")
