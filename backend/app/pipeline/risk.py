"""Адаптер между конвейером и риск-моделью risk/api.py (владелец — Risk & AI).

Здесь только перевод форматов: ответы источников из БД → risk.features.build_features(),
анкета → LoanRequest, risk.api.Decision → DecisionOut, с которым работает оформление решения.
Сама логика скоринга и политики — в risk/; бэкенд её не дублирует.
"""

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from risk import api
from risk.features import Features, build_features
from risk.policy import product_rate_pct
from risk.products import get_product

# Коды источников в БД (ExternalCheck.source) → ключи, которые ждёт risk.features.
SOURCE_KEYS = {
    "EGRUL": "egrul",
    "PB": "pb",
    "BKI": "bki",
    "FSSP": "fssp",
    "KAD": "kad",
    "EFRSB": "efrsb",
    "SANCTIONS": "sanctions",
    "TURNOVER": "turnover",
}
# Сколько дней ждать перед новой заявкой после отказа (плейсхолдер {retry_days} в ru.json).
RETRY_DAYS_AFTER_REJECT = 90


@dataclass
class OfferDraft:
    kind: str
    product_code: str
    amount_rub: int
    term_months: int
    rate_pct: float
    umbrella_guarantee: bool = False


@dataclass
class InfoRequestDraft:
    what: str
    kind: str
    comment: str | None = None
    due_in_days: int | None = None


@dataclass
class DecisionOut:
    """Решение в форме, которую оформляет app/services/decisions.py — и для движка, и для андеррайтера."""

    outcome: str
    reason_codes: list[str]
    stop_factors: list[str] = field(default_factory=list)
    offers: list[OfferDraft] = field(default_factory=list)
    info_request: InfoRequestDraft | None = None
    # Для MANUAL_REVIEW — что предложил бы движок без ручной проверки.
    recommendation: "DecisionOut | None" = None
    retry_days: int | None = None
    policy_version: str = ""
    limit_rub: int | None = None


def application_form(app: Any) -> dict[str, Any]:
    """Анкета заявки в форме, которую понимают build_features() и LoanRequest.from_form()."""
    return {
        "product_code": app.product_code,
        "amount_rub": app.amount_rub,
        "term_months": app.term_months,
        "declared_monthly_revenue_rub": app.declared_monthly_revenue_rub,
        "current_loans_payment_rub": app.current_loans_payment_rub,
        "collateral": app.collateral,
        "consents": app.consents or {},
    }


def features(
    sources: dict[str, dict[str, Any]], form: dict[str, Any], as_of: date, extra_turnover_rub: int = 0
) -> Features:
    by_key = {SOURCE_KEYS[code]: data for code, data in sources.items() if code in SOURCE_KEYS}
    return build_features(by_key, form, as_of, extra_turnover_rub=extra_turnover_rub)


def score(f: Features, form: dict[str, Any], policy: dict[str, Any]) -> api.ScoreResult:
    return api.score(f, api.LoanRequest.from_form(form), policy)


def score_from_row(row: Any) -> api.ScoreResult:
    """ScoreResult из сохранённой строки score_results — решение принимается по тому же баллу."""
    return api.ScoreResult(
        score=int(row.score),
        grade=row.grade,
        pd=row.pd,
        model_version=row.model_version,
        factors=[api.FactorContribution(**f) for f in row.factors],
        reason_codes=list(row.reason_codes),
        skipped=row.skipped,
    )


def score_factors(result: api.ScoreResult) -> list[dict[str, Any]]:
    return [asdict(f) for f in result.factors]


def _offers(decision: api.Decision) -> list[OfferDraft]:
    return [
        OfferDraft(str(o.kind), o.product_code, o.amount_rub, o.term_months, o.rate_pct, o.umbrella_guarantee)
        for o in decision.offers
    ]


def decide(
    f: Features,
    form: dict[str, Any],
    result: api.ScoreResult,
    policy: dict[str, Any],
    *,
    answered_info_requests: list[str],
) -> DecisionOut:
    decision = api.decide(
        f, api.LoanRequest.from_form(form), result, policy, answered_info_requests=answered_info_requests
    )
    outcome = str(decision.outcome)
    out = DecisionOut(
        outcome=outcome,
        reason_codes=list(decision.reason_codes),
        stop_factors=list(decision.stop_factors),
        policy_version=decision.policy_version,
        limit_rub=decision.limit_rub,
        retry_days=RETRY_DAYS_AFTER_REJECT if outcome == "REJECTED" else None,
    )
    if decision.info_request is not None:
        ir = decision.info_request
        out.info_request = InfoRequestDraft(ir.what, ir.kind, due_in_days=ir.due_in_days)
    if outcome == "MANUAL_REVIEW":
        # Предложения движка уходят андеррайтеру как рекомендация, клиенту — нет.
        if decision.recommendation is not None:
            out.recommendation = DecisionOut(
                outcome=str(decision.recommendation),
                reason_codes=[],
                offers=_offers(decision),
                policy_version=decision.policy_version,
                limit_rub=decision.limit_rub,
            )
    else:
        out.offers = _offers(decision)
    return out


def offer_rate(product_code: str, grade: str, policy: dict[str, Any], *, collateral_covers: bool) -> float:
    """Ставка по политике — для предложений андеррайтера, как у автоматического решения."""
    grade = grade if grade in policy["grade_premium_pp"] else "D"
    return product_rate_pct(get_product(product_code), grade, policy, collateral_covers=collateral_covers)
