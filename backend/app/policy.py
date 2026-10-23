"""Версии кредитной политики: админ меняет пороги и ставки без релиза.

Смысл параметров задаёт Risk & AI (risk/policy.py, POLICY_V1) — здесь только хранение версий,
проверка значений и аудит. Версии лежат в таблице policies, активна последняя. Решение
записывает версию, по которой принято (decisions.policy_version), и воспроизводимо.
Скоринговая модель (баллы и рейтинги) — не политика: её версионирует Risk & AI.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import audit
from app.errors import field_error, validation
from app.models import Policy, utcnow
from app.security import CurrentUser
from risk.policy import POLICY_V1

Grade = Literal["A", "B", "C", "D"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GradeMap(_Strict):
    A: float
    B: float
    C: float
    D: float


class GradeMapWithE(GradeMap):
    E: float


class Umbrella(_Strict):
    share: float = Field(gt=0, lt=1, description="Доля кредита под поручительством Корпорации МСП")
    excluded_okved_prefixes: list[str] = Field(description="ОКВЭД, для которых поручительство не даём")
    grades: list[Grade] = Field(min_length=1, description="Рейтинги, которым предлагаем поручительство")


class PolicyParams(_Strict):
    """Параметры risk/policy.py. Названия и смысл — как в POLICY_V1 от Risk & AI."""

    key_rate_pct: float = Field(gt=0, lt=100)
    grade_premium_pp: GradeMap
    grade_limit_multiplier: GradeMapWithE
    max_debt_load: float = Field(gt=0, le=1)
    collateral_discount_pp: float = Field(ge=0)
    collateral_ltv: float = Field(gt=0, le=1)
    turnover_mismatch_info_request: float = Field(gt=0, le=1)
    stop_overdue_days: int = Field(ge=1)
    umbrella: Umbrella
    amount_step_rub: int = Field(ge=1)
    max_client_reasons: int = Field(ge=1, le=10)
    info_request_due_days: int = Field(ge=1, le=30)


FIELDS = set(PolicyParams.model_fields)


def default_params() -> dict[str, Any]:
    """Политика v1 — значения из risk/policy.py, без копии цифр в бэкенде."""
    return PolicyParams.model_validate({k: v for k, v in POLICY_V1.items() if k in FIELDS}).model_dump()


def _merge(base: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """Глубокое слияние: {"grade_premium_pp": {"C": 4}} меняет только C, остальные рейтинги остаются."""
    merged = dict(base)
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _stored(params: dict[str, Any]) -> dict[str, Any]:
    """Сохранённая версия поверх v1: новые параметры берут значение по умолчанию, устаревшие игнорируются."""
    known = {k: v for k, v in params.items() if k in FIELDS}
    return PolicyParams.model_validate(_merge(default_params(), known)).model_dump()


def active(session: Session) -> tuple[str, dict[str, Any]]:
    """Активная политика: (версия, параметры для risk.api с ключом version)."""
    row = session.scalars(select(Policy).order_by(Policy.id.desc())).first()
    version, params = ("v1", default_params()) if row is None else (row.version, _stored(row.params))
    return version, {**params, "version": version}


def active_row(session: Session) -> Policy:
    """Активная версия как запись; если версий нет — создаёт v1."""
    ensure_initial(session)
    session.flush()
    return session.scalars(select(Policy).order_by(Policy.id.desc())).first()


def view(row: Policy) -> dict[str, Any]:
    return {
        "version": row.version,
        "params": _stored(row.params),
        "comment": row.comment,
        "created_at": row.created_at.isoformat(),
        "created_by": None
        if row.created_by is None
        else {"type": "ADMIN", "user_id": str(row.created_by), "name": row.created_by_name},
    }


def ensure_initial(session: Session) -> bool:
    """Создаёт v1, если версий ещё нет (для сида). True — создана."""
    if session.scalar(select(func.count()).select_from(Policy)):
        return False
    session.add(
        Policy(version="v1", params=default_params(), comment="Политика v1 от Risk & AI (risk/policy.py)")
    )
    return True


def create_version(session: Session, user: CurrentUser, changes: dict[str, Any], comment: str) -> Policy:
    """Новая версия = активная + изменения. Невалидные значения → 422 с путём к полю."""
    current_version, current = active(session)
    current.pop("version")
    try:
        params = PolicyParams.model_validate(_merge(current, changes)).model_dump()
    except ValidationError as exc:
        errors = [
            field_error(".".join(["params", *map(str, e["loc"])]), "INVALID_FORMAT") for e in exc.errors()
        ]
        raise validation(errors) from exc
    count = session.scalar(select(func.count()).select_from(Policy)) or 0
    policy = Policy(
        version=f"v{max(count, 1) + 1}",
        params=params,
        comment=comment,
        created_by=user.id,
        created_by_name=user.full_name,
        created_at=utcnow(),
    )
    session.add(policy)
    session.flush()
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="policy.updated",
        entity_type="policy",
        entity_id=policy.version,
        before={"version": current_version, "params": current},
        after={"version": policy.version, "params": params, "comment": comment},
    )
    return policy
