"""ORM-модели кредитного API.

Схема БД меняется только миграциями в migrations/versions; тест test_migrations
сверяет миграции с этими моделями.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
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
# BIGINT-ключ журналов в Postgres; в SQLite автоинкремент бывает только у INTEGER PRIMARY KEY.
BigId = BigInteger().with_variant(Integer(), "sqlite")


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """Время из БД в UTC: Postgres отдаёт его с поясом сессии, SQLite тестов — без пояса."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def in_check(column: str, values: type[StrEnum]) -> str:
    """SQL-условие «значение из enum» для CheckConstraint; миграции используют ту же функцию."""
    return f"{column} IN ({', '.join(repr(v.value) for v in values)})"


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


class OrgRole(StrEnum):
    """Роль клиента внутри организации: кто что может делать с заявкой."""

    OWNER = "OWNER"  # руководитель: подаёт, принимает оферту, подписывает
    AUTHORIZED = "AUTHORIZED"  # уполномоченный сотрудник: заполняет и подаёт
    ACCOUNTANT = "ACCOUNTANT"  # бухгалтер: заполняет, отвечает на дозапросы, загружает документы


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
        CheckConstraint(in_check("role", UserRole), name="role"),
        CheckConstraint("role <> 'CLIENT' OR org_inn IS NOT NULL", name="client_has_org"),
        CheckConstraint(f"org_role IS NULL OR {in_check('org_role', OrgRole)}", name="org_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Естественный ключ для upsert в сиде и связи с учёткой в IdP.
    login: Mapped[str] = mapped_column(String(64), unique=True)
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32))
    # ИНН организации клиента. Станет внешним ключом, когда появится таблица organizations.
    org_inn: Mapped[str | None] = mapped_column(String(12), index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    # scrypt-хэш пароля (app.security); у демо-учёток один пароль из DEMO_PASSWORD.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # Роль внутри организации клиента (OrgRole); у сотрудников банка — NULL.
    org_role: Mapped[str | None] = mapped_column(String(16))


class ApplicationStatus(StrEnum):
    """Статусы заявки. Ключи совпадают с copy/ru.json → status; переходы — app/state_machine.py."""

    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    VALIDATING = "VALIDATING"
    INFO_REQUESTED = "INFO_REQUESTED"
    ENRICHING = "ENRICHING"
    ENRICHMENT_PENDING = "ENRICHMENT_PENDING"
    SCORING = "SCORING"
    DECISION = "DECISION"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    APPROVED = "APPROVED"
    COUNTER_OFFER = "COUNTER_OFFER"
    OFFER_ACCEPTED = "OFFER_ACCEPTED"
    SIGNING = "SIGNING"
    SIGNED = "SIGNED"
    DISBURSING = "DISBURSING"
    DISBURSEMENT_FAILED = "DISBURSEMENT_FAILED"
    DISBURSED = "DISBURSED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    OFFER_DECLINED = "OFFER_DECLINED"


class ActorType(StrEnum):
    """Кто совершил действие: роль пользователя или конвейер."""

    CLIENT = "CLIENT"
    UNDERWRITER = "UNDERWRITER"
    ADMIN = "ADMIN"
    SYSTEM = "SYSTEM"


class Application(TimestampMixin, Base):
    """Заявка — главный объект. Статус меняется только через app.state_machine.transition()."""

    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint(in_check("status", ApplicationStatus), name="status"),
        CheckConstraint("amount_rub IS NULL OR amount_rub > 0", name="amount_positive"),
        CheckConstraint("term_months IS NULL OR term_months > 0", name="term_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Номер для людей: CR-2026-000123.
    number: Mapped[str] = mapped_column(String(32), unique=True)
    # Организация-заявитель; по ней клиент видит только свои заявки (защита от BOLA).
    org_inn: Mapped[str] = mapped_column(String(12), index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(32), index=True, default=ApplicationStatus.DRAFT)
    # Оптимистическая блокировка: SQLAlchemy увеличивает версию при каждом UPDATE
    # и проверяет её в WHERE; клиент присылает версию, которую видел.
    version: Mapped[int] = mapped_column(Integer)

    # Анкета. В черновике всё необязательно, полноту проверяет подача.
    product_code: Mapped[str | None] = mapped_column(ForeignKey("products.code"))
    amount_rub: Mapped[int | None]
    term_months: Mapped[int | None]
    purpose: Mapped[str | None] = mapped_column(String(500))
    goal: Mapped[str | None] = mapped_column(String(32))
    declared_monthly_revenue_rub: Mapped[int | None]
    current_loans_payment_rub: Mapped[int | None]
    collateral: Mapped[dict[str, Any] | None] = mapped_column(JsonB)
    consents: Mapped[dict[str, Any]] = mapped_column(JsonB, default=dict)

    # Плейсхолдеры текста текущего статуса (copy/ru.json): what, due_date, source, …
    status_context: Mapped[dict[str, Any]] = mapped_column(JsonB, default=dict)
    # Когда воркеру вернуться к заявке: истечение дозапроса и оферты, повтор обогащения и выдачи.
    next_action_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __mapper_args__ = {"version_id_col": version}


class StatusHistory(Base):
    """Журнал переходов. Из него восстанавливается вся история заявки; id — Last-Event-ID для SSE."""

    __tablename__ = "status_history"
    __table_args__ = (
        CheckConstraint(in_check("to_status", ApplicationStatus), name="to_status"),
        CheckConstraint(in_check("actor_type", ActorType), name="actor_type"),
    )

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(32))
    to_status: Mapped[str] = mapped_column(String(32))
    actor_type: Mapped[str] = mapped_column(String(16))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    actor_name: Mapped[str | None] = mapped_column(String(255))
    # Reason code (TURNOVER_MISMATCH, BKI, …) — машинный; comment — текст человека.
    reason: Mapped[str | None] = mapped_column(String(64))
    comment: Mapped[str | None] = mapped_column(Text)
    correlation_id: Mapped[str] = mapped_column(String(64))
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class AuditLog(Base):
    """Аудит действий: кто, что, над чем, до и после. Пишется в транзакции изменения."""

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    actor_type: Mapped[str] = mapped_column(String(16))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    action: Mapped[str] = mapped_column(String(64))
    entity_type: Mapped[str] = mapped_column(String(32))
    entity_id: Mapped[str] = mapped_column(String(64))
    before: Mapped[dict[str, Any] | None] = mapped_column(JsonB)
    after: Mapped[dict[str, Any] | None] = mapped_column(JsonB)
    correlation_id: Mapped[str] = mapped_column(String(64))


class OutboxEvent(Base):
    """Transactional outbox.

    Событие пишется в одной транзакции с изменением; воркер доставляет его at-least-once
    (SELECT … FOR UPDATE SKIP LOCKED), поэтому обработчики обязаны быть идемпотентными.
    """

    __tablename__ = "outbox_event"
    __table_args__ = (Index("ix_outbox_event_pending", "processed_at", "available_at"),)

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(64))
    aggregate_type: Mapped[str] = mapped_column(String(32))
    aggregate_id: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JsonB)
    correlation_id: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    # Не раньше этого момента: так воркер откладывает повтор после ошибки обработчика.
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)


class ExternalCheck(Base):
    """Ответ внешнего источника по заявке: одна строка на источник, перезаписывается при повторе."""

    __tablename__ = "external_checks"
    __table_args__ = (UniqueConstraint("application_id", "source"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    source: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16))  # OK, ERROR
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int | None]
    # Состояние circuit breaker'а источника на момент запроса: CLOSED, OPEN, HALF_OPEN.
    circuit_breaker: Mapped[str | None] = mapped_column(String(16))
    error: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict[str, Any] | None] = mapped_column(JsonB)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ScoreResult(Base):
    """Результат score(): снапшот признаков и версия модели — решение воспроизводимо."""

    __tablename__ = "score_results"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    model_version: Mapped[str] = mapped_column(String(32))
    score: Mapped[float]
    grade: Mapped[str] = mapped_column(String(1))
    pd: Mapped[float]
    factors: Mapped[list[dict[str, Any]]] = mapped_column(JsonB, default=list)
    reason_codes: Mapped[list[str]] = mapped_column(JsonB, default=list)
    skipped: Mapped[bool] = mapped_column(default=False)
    features: Mapped[dict[str, Any]] = mapped_column(JsonB, default=dict)
    # Вторая модель (challenger) на тех же признаках: андеррайтер сравнивает, на решение не влияет.
    challenger: Mapped[dict[str, Any] | None] = mapped_column(JsonB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class Decision(Base):
    """Кредитное решение: автоматическое (движок) или ручное (андеррайтер).

    is_recommendation — что предлагал движок по заявке на ручной проверке; клиент его не видит.
    """

    __tablename__ = "decisions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    outcome: Mapped[str] = mapped_column(String(32))
    decided_by: Mapped[str] = mapped_column(String(8))  # AUTO, MANUAL
    author_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    author_name: Mapped[str | None] = mapped_column(String(255))
    comment: Mapped[str | None] = mapped_column(Text)
    reason_codes: Mapped[list[str]] = mapped_column(JsonB, default=list)
    stop_factors: Mapped[list[str]] = mapped_column(JsonB, default=list)
    policy_version: Mapped[str] = mapped_column(String(32))
    is_recommendation: Mapped[bool] = mapped_column(default=False)
    explanation: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class Offer(Base):
    """Предложение банка: одно при одобрении, 2–3 варианта при контрпредложении."""

    __tablename__ = "offers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    decision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("decisions.id"))
    kind: Mapped[str] = mapped_column(String(32))
    product_code: Mapped[str] = mapped_column(ForeignKey("products.code"))
    amount_rub: Mapped[int]
    term_months: Mapped[int]
    rate_pct: Mapped[float]
    monthly_payment_rub: Mapped[int]
    overpayment_rub: Mapped[int]
    umbrella_guarantee: Mapped[bool] = mapped_column(default=False)
    schedule: Mapped[list[dict[str, Any]]] = mapped_column(JsonB, default=list)
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")  # ACTIVE, ACCEPTED, DECLINED, EXPIRED
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfoRequest(Base):
    """Дозапрос: от конвейера (при приёме или решении) или от андеррайтера."""

    __tablename__ = "info_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    what: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))  # DOCUMENT, TEXT
    comment: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="OPEN")  # OPEN, ANSWERED, EXPIRED
    created_by_type: Mapped[str] = mapped_column(String(16))
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_name: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    answer_text: Mapped[str | None] = mapped_column(Text)
    document_ids: Mapped[list[str]] = mapped_column(JsonB, default=list)
    # Что ответ добавляет к признакам, например {"additional_monthly_turnover_rub": 1100000}.
    answer_data: Mapped[dict[str, Any]] = mapped_column(JsonB, default=dict)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Document(Base):
    """Документ заявки. Содержимое — в БД: до 10 МБ, для демо проще отдельного хранилища."""

    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    info_request_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("info_requests.id"))
    kind: Mapped[str] = mapped_column(String(32))
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int]
    content: Mapped[bytes] = mapped_column(LargeBinary)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    extracted_fields: Mapped[dict[str, Any] | None] = mapped_column(JsonB)


class Contract(Base):
    """Договор по принятой оферте. В БД только хэш кода подписания."""

    __tablename__ = "contracts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), unique=True)
    offer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("offers.id"))
    number: Mapped[str] = mapped_column(String(32), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="READY_TO_SIGN")  # READY_TO_SIGN, SIGNED
    signing_code_hash: Mapped[str | None] = mapped_column(String(255))
    signing_code_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class Disbursement(Base):
    """Выдача через АБС. Повтор идёт с тем же ключом идемпотентности — деньги не уйдут дважды."""

    __tablename__ = "disbursements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id"), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")  # PENDING, FAILED, DONE
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    loan_id: Mapped[str | None] = mapped_column(String(64))
    amount_rub: Mapped[int]
    account_mask: Mapped[str | None] = mapped_column(String(16))
    last_error: Mapped[str | None] = mapped_column(Text)
    disbursed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Policy(Base):
    """Версия кредитной политики (app/policy.py). Активная — с наибольшим id; строки не меняются."""

    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(16), unique=True)
    params: Mapped[dict[str, Any]] = mapped_column(JsonB)
    comment: Mapped[str] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_name: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class IdempotencyRecord(Base):
    """Ответ на команду с Idempotency-Key: повтор с тем же ключом и телом возвращает его же."""

    __tablename__ = "idempotency_records"
    __table_args__ = (UniqueConstraint("user_id", "key"),)

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    key: Mapped[str] = mapped_column(String(64))
    endpoint: Mapped[str] = mapped_column(String(255))
    request_hash: Mapped[str] = mapped_column(String(64))
    response_status: Mapped[int]
    response_body: Mapped[dict[str, Any]] = mapped_column(JsonB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
