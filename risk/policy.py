"""Кредитная политика: стоп-факторы, ставка, лимит. Владелец — Risk & AI.

Скоринг даёт рейтинг, а политика по нему решает, сколько и под какой процент дать.
Параметры пока здесь, в субботу переедут в policy/v1.yaml.
"""

from collections.abc import Mapping
from typing import Any

from risk import calc
from risk.features import CreditHistory, Features

POLICY_V1: dict[str, Any] = {
    "version": "v1",
    "key_rate_pct": 14.0,  # ключевая ЦБ, проверить после 23.10
    "grade_premium_pp": {"A": 0.0, "B": 1.5, "C": 3.5, "D": 6.0},  # надбавка к ставке за рейтинг
    "grade_limit_multiplier": {"A": 1.0, "B": 0.8, "C": 0.6, "D": 0.4, "E": 0.0},
    "max_debt_load": 0.40,  # все платежи по кредитам не больше 40% оборота
    "collateral_discount_pp": 1.0,  # скидка к ставке, если есть залог
    "collateral_ltv": 0.8,  # даём не больше 80% стоимости залога
    "turnover_mismatch_info_request": 0.5,  # выручка в анкете на 50% выше оборотов — просим выписку
    "stop_overdue_days": 90,
    "umbrella": {"share": 0.5, "excluded_okved_prefixes": ["47"], "grades": ["A", "B", "C"]},  # МСП
    "amount_step_rub": 100_000,  # суммы в контрпредложениях округляем вниз до 100 тыс.
    "max_client_reasons": 3,
    "info_request_due_days": 3,
}


def product_rate_pct(
    product: Mapping[str, Any],
    grade: str,
    policy: Mapping[str, Any] = POLICY_V1,
    *,
    collateral_covers: bool = False,
) -> float:
    """Ставка = ключевая + спред продукта + премия за рейтинг − скидка за залог."""
    rate = policy["key_rate_pct"] + product["risk_params"]["spread_pp"] + policy["grade_premium_pp"][grade]
    if collateral_covers:
        rate -= policy["collateral_discount_pp"]
    return round(rate, 2)


def base_rate_pct(product: Mapping[str, Any], policy: Mapping[str, Any] = POLICY_V1) -> float:
    """Ставка «от» для витрины: лучший рейтинг, без залога."""
    return product_rate_pct(product, "A", policy)


def debt_load(features: Features, amount_rub: int, term_months: int, rate_pct: float) -> float:
    """Какая доля оборота уйдёт на платежи по кредитам вместе с новым."""
    payments = features.current_loans_payment_rub + calc.annuity(amount_rub, term_months, rate_pct)
    if features.avg_monthly_turnover_rub <= 0:
        return float("inf")
    return payments / features.avg_monthly_turnover_rub


def credit_limit(
    product: Mapping[str, Any],
    features: Features,
    grade: str,
    term_months: int,
    rate_pct: float,
    policy: Mapping[str, Any] = POLICY_V1,
    *,
    collateral_value_rub: int = 0,
    turnover_boost: float = 1.0,
) -> int:
    """Лимит — минимум из: максимума продукта, лимита по оборотам, по нагрузке и по залогу.

    turnover_boost нужен для поручительства МСП: с ним можно дать больше.
    """
    turnover = features.avg_monthly_turnover_rub
    by_turnover = (
        product["risk_params"]["turnover_multiple"]
        * turnover
        * policy["grade_limit_multiplier"][grade]
        * turnover_boost
    )
    free_payment = int(policy["max_debt_load"] * turnover) - features.current_loans_payment_rub
    by_load = calc.max_amount_for_payment(free_payment, term_months, rate_pct)
    limit = min(product["max_amount_rub"], int(by_turnover), by_load)
    if product["risk_params"].get("collateral_required"):
        limit = min(limit, int(policy["collateral_ltv"] * collateral_value_rub))
    return max(limit, 0)


def stop_factors(features: Features, policy: Mapping[str, Any] = POLICY_V1) -> list[str]:
    """Любой из них — сразу отказ."""
    stops = []
    if features.stop_list_hit:
        stops.append("STOP_LIST")
    if not features.company_active:
        stops.append("COMPANY_INACTIVE")
    if features.bankruptcy_record:
        stops.append("BANKRUPTCY_EFRSB")
    if not features.bki_consent:
        stops.append("CONSENT_MISSING")
    if features.bki_overdue_days_max >= policy["stop_overdue_days"]:
        stops.append("BKI_DELINQUENCY_30P")
    return stops


def negative_info(features: Features) -> list[str]:
    """Что плохого нашли в источниках — чтобы объяснить отказ."""
    codes = []
    if features.credit_history == CreditHistory.OVERDUE_30P or features.bki_overdue_days_max >= 30:
        codes.append("BKI_DELINQUENCY_30P")
    if features.fssp_proceedings > 0:
        codes.append("FSSP_PROCEEDINGS")
    if features.tax_debt_rub > 0:
        codes.append("TAX_DEBT")
    if features.lawsuits_sum_rub > 0:
        codes.append("LAWSUITS")
    return codes


def umbrella_allowed(features: Features, grade: str, policy: Mapping[str, Any] = POLICY_V1) -> bool:
    rules = policy["umbrella"]
    excluded = any(features.okved.startswith(prefix) for prefix in rules["excluded_okved_prefixes"])
    return grade in rules["grades"] and not excluded


def round_down(amount_rub: int, policy: Mapping[str, Any] = POLICY_V1) -> int:
    step = policy["amount_step_rub"]
    return amount_rub // step * step
