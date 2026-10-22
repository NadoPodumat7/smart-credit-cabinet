"""Версии кредитной политики и роли внутри организации клиента

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

json_b = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
big_id = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "policies",
        sa.Column("id", big_id, autoincrement=True, nullable=False),
        sa.Column("version", sa.String(length=16), nullable=False),
        sa.Column("params", json_b, nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_by_name", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_policies")),
        sa.UniqueConstraint("version", name=op.f("uq_policies_version")),
    )
    # batch: SQLite тестов не умеет ALTER TABLE ADD CONSTRAINT, Postgres выполнит обычный ALTER.
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("org_role", sa.String(length=16), nullable=True))
        batch.create_check_constraint(
            "org_role", "org_role IS NULL OR org_role IN ('OWNER', 'AUTHORIZED', 'ACCOUNTANT')"
        )
    # Существующие клиенты — руководители своих организаций.
    op.execute("UPDATE users SET org_role = 'OWNER' WHERE role = 'CLIENT'")


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("org_role", type_="check")
        batch.drop_column("org_role")
    op.drop_table("policies")
