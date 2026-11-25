"""add agent_enabled and limit_notified_at to businesses

Revision ID: a7c1e4f2b9d0
Revises: ceab5daa137b
Create Date: 2026-11-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7c1e4f2b9d0'
down_revision: Union[str, Sequence[str], None] = 'ceab5daa137b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Existing businesses keep the AI on.
    op.add_column('businesses', sa.Column('agent_enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False))
    op.add_column('businesses', sa.Column('limit_notified_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('businesses', 'limit_notified_at')
    op.drop_column('businesses', 'agent_enabled')
