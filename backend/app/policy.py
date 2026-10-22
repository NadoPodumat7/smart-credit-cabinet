"""Кредитная политика: пороги и ставки, которые админ меняет без релиза.

Версии хранятся в таблице policies, активная — последняя. Решение записывает версию политики,
по которой принято (decisions.policy_version), поэтому старые решения воспроизводимы.
Скоринговая модель (баллы и рейтинги) — не политика: её версионирует Risk & AI.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.errors import field_error, validation
from app.models import Policy, utcnow
from app.security import CurrentUser

Grade = Literal["A", "B", "C", "D"]
ProductCode = Literal["EXPRESS", "OVERDRAFT", "CREDIT_LINE", "DEVELOPMENT"]


class PolicyParams(BaseModel):
    """Параметры политики v1 (исследование, B7). Значения по умолчанию — версия v1."""

    model_config = ConfigDict(extra="forbid")

    key_rate_pct: float = Field(default=16.5, gt=0, lt=100, description="Ключевая ставка, %")
    risk_premium_pp: dict[Grade, float] = Field(
        default={"A": 0.0, "B": 1.5, "C": 3.0, "D": 5.0}, description="Надбавка к ставке за рейтинг, п. п."
    )
    collateral_discount_pp: float = Field(default=1.0, ge=0, description="Скидка за залог, п. п.")
    umbrella_discount_pp: float = Field(
        default=1.0, ge=0, description="Скидка за зонтичное поручительство, п. п."
    )
    max_debt_load: float = Field(default=0.40, gt=0, le=1, description="Предельная долговая нагрузка")
    limit_multiplier: dict[Grade, float] = Field(
        default={"A": 1.0, "B": 0.8, "C": 0.6, "D": 0.4}, description="Множитель лимита по рейтингу"
    )
    turnover_multiple: dict[ProductCode, float] = Field(
        default={"EXPRESS": 3, "OVERDRAFT": 1, "CREDIT_LINE": 3, "DEVELOPMENT": 3},
        description="Лимит не больше стольких месячных оборотов",
    )
    auto_decision_limit_rub: int = Field(
        default=10_000_000, ge=0, description="Выше этой суммы решение принимает андеррайтер"
    )
    turnover_mismatch_threshold: float = Field(
        default=0.50, gt=0, le=1, description="Расхождение анкеты и оборотов, при котором нужен дозапрос"
    )
    retry_days_after_reject: int = Field(
        default=90, ge=0, description="Через сколько дней можно подать снова"
    )


def default_params() -> dict[str, Any]:
    return PolicyParams(key_rate_pct=settings.key_rate_pct).model_dump()


def active(session: Session) -> tuple[str, dict[str, Any]]:
    """Активная версия политики: (версия, параметры). Пустая таблица — v1 по умолчанию."""
    policy = session.scalars(select(Policy).order_by(Policy.id.desc())).first()
    if policy is None:
        return "v1", default_params()
    # Новые параметры, которых не было в старой версии, берут значение по умолчанию.
    return policy.version, PolicyParams.model_validate({**default_params(), **policy.params}).model_dump()


def active_row(session: Session) -> Policy:
    """Активная версия как запись; если версий нет — создаёт v1."""
    ensure_initial(session)
    session.flush()
    return session.scalars(select(Policy).order_by(Policy.id.desc())).first()


def view(row: Policy) -> dict[str, Any]:
    params = PolicyParams.model_validate({**default_params(), **row.params}).model_dump()
    return {
        "version": row.version,
        "params": params,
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
    session.add(Policy(version="v1", params=default_params(), comment="Политика v1 из исследования (B7)"))
    return True


def create_version(session: Session, user: CurrentUser, changes: dict[str, Any], comment: str) -> Policy:
    """Новая версия = активная + изменения. Невалидные значения → 422 с путём к полю."""
    current_version, current = active(session)
    try:
        params = PolicyParams.model_validate({**current, **changes}).model_dump()
    except ValueError as exc:
        errors = [
            field_error(".".join(["params", *map(str, e["loc"])]), "INVALID_FORMAT")
            for e in getattr(exc, "errors", lambda: [])()
        ]
        raise validation(errors or [field_error("params", "INVALID_FORMAT")]) from exc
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
