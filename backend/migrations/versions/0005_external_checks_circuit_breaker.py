"""Состояние circuit breaker'а источника в external_checks

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("external_checks", sa.Column("circuit_breaker", sa.String(length=16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("external_checks") as batch:
        batch.drop_column("circuit_breaker")
