"""Адаптер риск-модели: build_features() → score() → decide().

ЗАГЛУШКА Backend Core до risk/api.py (Risk & AI). Экспертная scorecard v1 и политика из
исследования (раздел B7) — на них посчитаны `expected` в data/personas.yaml, golden-тест
tests/test_risk_stub.py проверяет все пять персон. Когда Risk & AI отдаст risk/api.py,
меняются только тела трёх функций; конвейер зависит от их сигнатур и dataclass'ов ниже.

Скоринг (риск заёмщика) отделён от решения (что дать по продукту): одинаковый балл даёт
разные условия для разных продуктов и сумм.
"""

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from risk.calc import annuity
from risk.products import AUTO_DECISION_LIMIT_RUB

MODEL_VERSION = "scorecard-v1-stub"
POLICY_VERSION = "v1-stub"

GRADES = [(400, "A", 0.01), (330, "B", 0.025), (260, "C", 0.05), (200, "D", 0.10), (0, "E", 0.30)]
RISK_PREMIUM_PP = {"A": 0.0, "B": 1.5, "C": 3.0, "D": 5.0}
LIMIT_MULTIPLIER = {"A": 1.0, "B": 0.8, "C": 0.6, "D": 0.4}
# Во сколько месячных оборотов максимум лимит по продукту.
TURNOVER_MULTIPLE = {"EXPRESS": 3, "OVERDRAFT": 1, "CREDIT_LINE": 3, "DEVELOPMENT": 3}
MAX_DEBT_LOAD = 0.40
UMBRELLA_DISCOUNT_PP = 1.0
COLLATERAL_DISCOUNT_PP = 1.0
MISMATCH_INFO_THRESHOLD = 0.50
RETRY_DAYS_AFTER_REJECT = 90


@dataclass
class ScoreOut:
    score: float
    grade: str
    pd: float
    factors: list[dict[str, Any]]
    reason_codes: list[str]
    model_version: str = MODEL_VERSION
    skipped: bool = False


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
    comment: str


@dataclass
class DecisionOut:
    outcome: str
    reason_codes: list[str]
    stop_factors: list[str] = field(default_factory=list)
    offers: list[OfferDraft] = field(default_factory=list)
    info_request: InfoRequestDraft | None = None
    # Для MANUAL_REVIEW — что предложил бы движок без ручной проверки.
    recommendation: "DecisionOut | None" = None
    retry_days: int | None = None
    policy_version: str = POLICY_VERSION


def months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)


def base_rate(product: dict[str, Any], key_rate_pct: float) -> float:
    return round(key_rate_pct + product["risk_params"]["spread_pp"], 2)


def build_features(
    application: dict[str, Any],
    sources: dict[str, dict[str, Any]],
    product: dict[str, Any],
    *,
    key_rate_pct: float,
    today: date,
    extra_turnover_rub: int = 0,
) -> dict[str, Any]:
    """Признаки из анкеты и ответов источников (схема — будущий risk/features.py)."""
    egrul, pb, bki = sources["EGRUL"], sources["PB"], sources["BKI"]
    turnover = sources["TURNOVER"]["avg_monthly"] + extra_turnover_rub
    declared = application.get("declared_monthly_revenue_rub") or 0
    new_payment = annuity(
        application["amount_rub"], application["term_months"], base_rate(product, key_rate_pct)
    )
    payments = bki.get("current_monthly_payments", 0)
    return {
        "business_age_months": months_between(date.fromisoformat(egrul["registration_date"]), today),
        "company_status": egrul.get("status", "ACTIVE"),
        "okved": egrul.get("okved"),
        "okved_risk": egrul.get("okved_risk", "MEDIUM"),
        "avg_monthly_turnover_rub": turnover,
        "declared_monthly_revenue_rub": declared,
        "turnover_mismatch": round((declared - turnover) / declared, 4) if declared > turnover else 0.0,
        "current_monthly_payments_rub": payments,
        "new_payment_rub": new_payment,
        # Без оборотов нагрузка максимальная; не inf — признаки сохраняются в JSONB.
        "debt_load": round((payments + new_payment) / turnover, 4) if turnover else 99.0,
        "credit_history": bki.get("history", "NONE"),
        "overdue_days_max": bki.get("overdue_days_max", 0),
        "bki_requests_30d": bki.get("requests_30d", 0),
        "tax_debt_rub": pb.get("tax_debt", 0),
        "data_unreliable": bool(pb.get("unreliable") or pb.get("mass_address") or pb.get("mass_director")),
        "claims_sum_rub": sources["KAD"].get("claims_sum", 0),
        "fssp_proceedings": sources["FSSP"].get("proceedings", 0),
        "bankruptcy_records": bool(sources["EFRSB"].get("records")),
        "sanctions_hit": bool(sources["SANCTIONS"].get("hit")),
        "has_collateral": bool(application.get("collateral")),
    }


def stop_factors(f: dict[str, Any]) -> list[str]:
    codes = []
    if f["company_status"] != "ACTIVE":
        codes.append("COMPANY_INACTIVE")
    if f["bankruptcy_records"]:
        codes.append("BANKRUPTCY_EFRSB")
    if f["sanctions_hit"]:
        codes.append("STOP_LIST")
    if f["overdue_days_max"] > 30:
        codes.append("BKI_DELINQUENCY_30P")
    return codes


def _band(value: float, bands: list[tuple[float, int]]) -> int:
    """bands — (верхняя граница не включительно, баллы) по возрастанию."""
    for upper, points in bands:
        if value < upper:
            return points
    return bands[-1][1]


def _factor(name: str, value: Any, points: int, max_points: int, code: str | None = None) -> dict[str, Any]:
    return {"factor": name, "value": value, "points": points, "max_points": max_points, "reason_code": code}


HISTORY_POINTS = {"CLEAN": 90, "NONE": 50, "OVERDUE_LT30": 30, "OVERDUE_30P": 0}
HISTORY_CODES = {
    "NONE": "NO_CREDIT_HISTORY",
    "OVERDUE_LT30": "BKI_DELINQUENCY_LT30",
    "OVERDUE_30P": "BKI_DELINQUENCY_30P",
}
OKVED_POINTS = {"LOW": 40, "MEDIUM": 25, "HIGH": 10}


def score(f: dict[str, Any]) -> ScoreOut:
    """Экспертная scorecard v1 (исследование, B7): 10 факторов, максимум 500 баллов."""
    age, turnover, load = f["business_age_months"], f["avg_monthly_turnover_rub"], f["debt_load"]
    history, okved, requests = f["credit_history"], f["okved_risk"], f["bki_requests_30d"]
    tax, claims, fssp, mismatch = (
        f["tax_debt_rub"],
        f["claims_sum_rub"],
        f["fssp_proceedings"],
        f["turnover_mismatch"],
    )
    annual = turnover * 12 or 1

    factors = [
        _factor(
            "business_age_months",
            age,
            _band(age, [(12, 20), (36, 45), (math.inf, 70)]),
            70,
            "BUSINESS_AGE_SHORT" if age < 24 else None,
        ),
        _factor(
            "avg_monthly_turnover_rub",
            turnover,
            _band(turnover, [(300_000, 10), (1_000_000, 30), (5_000_001, 55), (math.inf, 70)]),
            70,
            "LOW_TURNOVER" if turnover < 300_000 else None,
        ),
        _factor(
            "debt_load",
            load,
            _band(load, [(0.20, 80), (0.35, 50), (0.50, 20), (math.inf, 0)]),
            80,
            "HIGH_DEBT_LOAD" if load > MAX_DEBT_LOAD else None,
        ),
        _factor("credit_history", history, HISTORY_POINTS.get(history, 50), 90, HISTORY_CODES.get(history)),
        _factor(
            "tax_debt_rub",
            tax,
            40 if tax == 0 else (20 if tax / annual < 0.01 else 0),
            40,
            "TAX_DEBT" if tax else None,
        ),
        _factor(
            "claims_sum_rub",
            claims,
            40 if claims == 0 else _band(claims / annual, [(0.05, 25), (0.15, 10), (math.inf, 0)]),
            40,
            "LAWSUITS" if claims else None,
        ),
        _factor("fssp_proceedings", fssp, 0 if fssp else 30, 30, "FSSP_PROCEEDINGS" if fssp else None),
        _factor(
            "okved_risk",
            okved,
            OKVED_POINTS.get(okved, 25),
            40,
            "INDUSTRY_RISK_HIGH" if okved == "HIGH" else None,
        ),
        _factor(
            "bki_requests_30d",
            requests,
            _band(requests, [(3, 20), (6, 10), (math.inf, 0)]),
            20,
            "MANY_BKI_REQUESTS" if requests > 5 else None,
        ),
        _factor(
            "turnover_mismatch",
            mismatch,
            _band(mismatch, [(0.20, 20), (0.50, 5), (math.inf, 0)]),
            20,
            "TURNOVER_MISMATCH" if mismatch > MISMATCH_INFO_THRESHOLD else None,
        ),
    ]
    total = sum(row["points"] for row in factors)
    grade, pd = next((g, p) for threshold, g, p in GRADES if total >= threshold)
    codes = [row["reason_code"] for row in factors if row["reason_code"]]
    # Стоп-фактор: балл считаем для досье, но решение принимается без него.
    return ScoreOut(total, grade, pd, factors, codes, skipped=bool(stop_factors(f)))


def _limit(f: dict[str, Any], product: dict[str, Any], grade: str, term: int, rate: float) -> int:
    by_turnover = TURNOVER_MULTIPLE[product["code"]] * f["avg_monthly_turnover_rub"] * LIMIT_MULTIPLIER[grade]
    free_payment = MAX_DEBT_LOAD * f["avg_monthly_turnover_rub"] - f["current_monthly_payments_rub"]
    r = rate / 1200
    by_load = free_payment * (1 - (1 + r) ** -term) / r if free_payment > 0 else 0
    limit = min(product["max_amount_rub"], by_turnover, by_load)
    return int(limit // 100_000 * 100_000)


def decide(
    application: dict[str, Any],
    f: dict[str, Any],
    s: ScoreOut,
    product: dict[str, Any],
    *,
    key_rate_pct: float,
) -> DecisionOut:
    stops = stop_factors(f)
    if stops:
        # Плюс открытые производства ФССП: клиенту важно знать и про них.
        codes = stops + [c for c in s.reason_codes if c not in stops and c == "FSSP_PROCEEDINGS"]
        return DecisionOut("REJECTED", codes, stop_factors=stops, retry_days=RETRY_DAYS_AFTER_REJECT)
    if f["data_unreliable"]:
        return DecisionOut("MANUAL_REVIEW", ["DATA_UNRELIABLE"])
    if f["turnover_mismatch"] > MISMATCH_INFO_THRESHOLD:
        return DecisionOut(
            "INFO_REQUESTED",
            ["TURNOVER_MISMATCH"],
            info_request=InfoRequestDraft(
                "BANK_STATEMENT_6M", "DOCUMENT", "Загрузите выписку по счёту в другом банке за 6 месяцев"
            ),
        )
    if f["business_age_months"] < product["min_business_age_months"]:
        return DecisionOut("REJECTED", ["BUSINESS_AGE_SHORT"], retry_days=RETRY_DAYS_AFTER_REJECT)
    grade = s.grade
    if grade not in product["risk_params"]["allowed_grades"]:
        return DecisionOut("REJECTED", s.reason_codes, retry_days=RETRY_DAYS_AFTER_REJECT)

    amount, term = application["amount_rub"], application["term_months"]
    discount = COLLATERAL_DISCOUNT_PP if f["has_collateral"] else 0.0
    rate = round(key_rate_pct + product["risk_params"]["spread_pp"] + RISK_PREMIUM_PP[grade] - discount, 2)
    limit = _limit(f, product, grade, term, rate)
    auto_limit = product["risk_params"].get("auto_decision_limit_rub", AUTO_DECISION_LIMIT_RUB)

    if amount <= limit:
        verdict = DecisionOut(
            "APPROVED", [], offers=[OfferDraft("REQUESTED", product["code"], amount, term, rate)]
        )
    elif limit >= product["min_amount_rub"]:
        longer = min(term + 12, product["max_term_months"])
        offers = [OfferDraft("SMALLER_AMOUNT", product["code"], limit, term, rate)]
        if longer > term:
            offers.append(OfferDraft("LONGER_TERM", product["code"], limit, longer, rate))
        if not str(f.get("okved") or "").startswith("47."):
            umbrella_rate = round(rate - UMBRELLA_DISCOUNT_PP, 2)
            offers.append(OfferDraft("UMBRELLA_MSP", product["code"], amount, longer, umbrella_rate, True))
        verdict = DecisionOut("COUNTER_OFFER", s.reason_codes, offers=offers)
    else:
        return DecisionOut("REJECTED", s.reason_codes or ["LOW_TURNOVER"], retry_days=RETRY_DAYS_AFTER_REJECT)

    if amount > auto_limit:
        return DecisionOut("MANUAL_REVIEW", ["AMOUNT_OVER_AUTO_LIMIT"], recommendation=verdict)
    return verdict
