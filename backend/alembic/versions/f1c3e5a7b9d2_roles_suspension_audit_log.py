"""User roles and suspension, and the admin audit log

users.role: owner (default) or admin. Admins are set directly in the database.
users.status: active (default) or suspended; a suspended user can't log in.
audit_logs: who did what to which record, and why (every admin action).

Revision ID: f1c3e5a7b9d2
Revises: e5b7c9d2a4f1
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f1c3e5a7b9d2"
down_revision: Union[str, Sequence[str], None] = "e5b7c9d2a4f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("role", sa.String(), server_default="owner", nullable=False))
    op.add_column("users", sa.Column("status", sa.String(), server_default="active", nullable=False))
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("target_type", sa.String(), nullable=False),
        sa.Column("target_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_column("users", "status")
    op.drop_column("users", "role")
