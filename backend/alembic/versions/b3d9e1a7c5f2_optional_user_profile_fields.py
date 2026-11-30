"""Make the old sign-up profile fields optional

Sign-up now asks only for name, email and password (Site Blueprint, Data sheet item 8),
so date of birth, nationality, gender, state, address and phone number may be empty.
Existing values are kept.

Revision ID: b3d9e1a7c5f2
Revises: a7c1e4f2b9d0
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3d9e1a7c5f2"
down_revision: Union[str, Sequence[str], None] = "a7c1e4f2b9d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_COLUMNS = {
    "dob": sa.Date(),
    "nationality": sa.String(),
    "gender": sa.String(),
    "state": sa.String(),
    "address": sa.String(),
    "phone_number": sa.String(),
}


def upgrade() -> None:
    for name, type_ in _COLUMNS.items():
        op.alter_column("users", name, existing_type=type_, nullable=True)


def downgrade() -> None:
    # Fails if any user has an empty value; fill them in before downgrading.
    for name, type_ in _COLUMNS.items():
        op.alter_column("users", name, existing_type=type_, nullable=False)
