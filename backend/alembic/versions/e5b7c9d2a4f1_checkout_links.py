"""Forr checkout links for customer orders

reference: the public, random code in the customer's link (/pay/<reference>). Each payment
attempt on Paystack gets its own paystack_reference, so a failed card can be retried.
customer_email: the email the customer gave on the checkout page (Paystack needs one).
checkout_url: the current Paystack payment page, reused if the customer reloads.

Revision ID: e5b7c9d2a4f1
Revises: d8a2f6c3b1e4
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5b7c9d2a4f1"
down_revision: Union[str, Sequence[str], None] = "d8a2f6c3b1e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("payments", sa.Column("reference", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("customer_email", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("checkout_url", sa.String(), nullable=True))
    op.create_index("ix_payments_reference", "payments", ["reference"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_payments_reference", table_name="payments")
    op.drop_column("payments", "checkout_url")
    op.drop_column("payments", "customer_email")
    op.drop_column("payments", "reference")
