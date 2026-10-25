"""Результат второй модели (challenger) рядом со скорингом

Revision ID: 0006
Revises: 0005
Create Date: 2026-10-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

json_b = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.add_column("score_results", sa.Column("challenger", json_b, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("score_results") as batch:
        batch.drop_column("challenger")
