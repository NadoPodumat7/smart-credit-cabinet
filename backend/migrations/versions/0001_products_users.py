"""products и users

Revision ID: 0001
Revises:
Create Date: 2026-10-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

json_b = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("min_amount_rub", sa.Integer(), nullable=False),
        sa.Column("max_amount_rub", sa.Integer(), nullable=False),
        sa.Column("min_term_months", sa.Integer(), nullable=False),
        sa.Column("max_term_months", sa.Integer(), nullable=False),
        sa.Column("min_business_age_months", sa.Integer(), nullable=False),
        sa.Column("risk_params", json_b, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "min_amount_rub > 0 AND min_amount_rub <= max_amount_rub", name=op.f("ck_products_amount_range")
        ),
        sa.CheckConstraint(
            "min_term_months > 0 AND min_term_months <= max_term_months", name=op.f("ck_products_term_range")
        ),
        sa.CheckConstraint("min_business_age_months >= 0", name=op.f("ck_products_business_age")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_products")),
        sa.UniqueConstraint("code", name=op.f("uq_products_code")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("login", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("org_inn", sa.String(length=12), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("role IN ('CLIENT', 'UNDERWRITER', 'ADMIN')", name=op.f("ck_users_role")),
        sa.CheckConstraint("role <> 'CLIENT' OR org_inn IS NOT NULL", name=op.f("ck_users_client_has_org")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("login", name=op.f("uq_users_login")),
    )
    op.create_index(op.f("ix_users_org_inn"), "users", ["org_inn"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_users_org_inn"), table_name="users")
    op.drop_table("users")
    op.drop_table("products")
