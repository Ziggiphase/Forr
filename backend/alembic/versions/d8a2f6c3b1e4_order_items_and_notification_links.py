"""Store what each order contains, and where each notification points

payments.items: the order lines the agent priced (product, name, quantity, unit price),
so Orders can list them and Analytics can rank top products.
notifications.link: the page a notification opens (e.g. that business's Billing).

Revision ID: d8a2f6c3b1e4
Revises: c41f7a2d8e90
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d8a2f6c3b1e4"
down_revision: Union[str, Sequence[str], None] = "c41f7a2d8e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("payments", sa.Column("items", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("notifications", sa.Column("link", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("notifications", "link")
    op.drop_column("payments", "items")
