"""Widen password reset token hashes to fit SHA-256 hex digests.

Revision ID: f7c4a2d18b60
Revises: e526d36ed404
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f7c4a2d18b60"
down_revision: Union[str, Sequence[str], None] = "e526d36ed404"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "password_reset_token",
        "token_hash",
        existing_type=sa.String(length=32),
        type_=sa.String(length=64),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "password_reset_token",
        "token_hash",
        existing_type=sa.String(length=64),
        type_=sa.String(length=32),
        existing_nullable=False,
    )
