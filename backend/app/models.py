"""ORM-модели кредитного API.

Схема БД меняется только миграциями в migrations/versions; тест test_migrations
сверяет миграции с этими моделями.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, CheckConstraint, DateTime, MetaData, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Предсказуемые имена ограничений, чтобы autogenerate и ручные миграции совпадали.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# JSONB в Postgres, обычный JSON в SQLite для тестов.
JsonB = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class UserRole(StrEnum):
    CLIENT = "CLIENT"
    UNDERWRITER = "UNDERWRITER"
    ADMIN = "ADMIN"


class Product(TimestampMixin, Base):
    """Кредитный продукт. Ставку здесь не храним: её считает decide() по политике."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("min_amount_rub > 0 AND min_amount_rub <= max_amount_rub", name="amount_range"),
        CheckConstraint("min_term_months > 0 AND min_term_months <= max_term_months", name="term_range"),
        CheckConstraint("min_business_age_months >= 0", name="business_age"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Естественный ключ: по нему сид делает upsert, на него ссылаются risk/ и фронт.
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    min_amount_rub: Mapped[int]
    max_amount_rub: Mapped[int]
    min_term_months: Mapped[int]
    max_term_months: Mapped[int]
    min_business_age_months: Mapped[int]
    # Параметры риск-политики (спред, допустимые рейтинги, лимит автоматического решения).
    # Схему задаёт Risk & AI в risk/products.py, бэкенд их не интерпретирует.
    risk_params: Mapped[dict[str, Any]] = mapped_column(JsonB, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)


class User(TimestampMixin, Base):
    """Учётная запись. Аутентификацию (Keycloak или JWT) делает Platform, здесь только профиль и роль."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN ({', '.join(repr(r.value) for r in UserRole)})", name="role"),
        CheckConstraint("role <> 'CLIENT' OR org_inn IS NOT NULL", name="client_has_org"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Естественный ключ для upsert в сиде и связи с учёткой в IdP.
    login: Mapped[str] = mapped_column(String(64), unique=True)
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32))
    # ИНН организации клиента. Станет внешним ключом, когда появится таблица organizations.
    org_inn: Mapped[str | None] = mapped_column(String(12), index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
