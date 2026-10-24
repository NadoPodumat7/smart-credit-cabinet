"""score() и decide() для бэкенда. Владелец — Risk & AI.

Как вызывать:
    features = build_features(sources, form, as_of)
    request = LoanRequest.from_form(form)
    result = score(features, request)
    decision = decide(features, request, result)

Без БД и сети: одни и те же входы всегда дают одно и то же решение.
id, сроки оферт и график с датами добавляет бэкенд.
"""

from collections.abc import Collection, Mapping
from dataclasses import asdict, dataclass, field, replace
from enum import StrEnum
from typing import Any

from risk import calc, scorecard, scorecard_v2
from risk.features import Features
from risk.policy import (
    POLICY_V1,
    credit_limit,
    debt_load,
    negative_info,
    product_rate_pct,
    round_down,
    stop_factors,
    umbrella_allowed,
)
from risk.products import get_product

BANK_STATEMENT_6M = "BANK_STATEMENT_6M"


class Outcome(StrEnum):
    APPROVED = "APPROVED"
    COUNTER_OFFER = "COUNTER_OFFER"
    REJECTED = "REJECTED"
    INFO_REQUESTED = "INFO_REQUESTED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class OfferKind(StrEnum):
    REQUESTED = "REQUESTED"
    SMALLER_AMOUNT = "SMALLER_AMOUNT"
    LONGER_TERM = "LONGER_TERM"
    OTHER_PRODUCT = "OTHER_PRODUCT"
    UMBRELLA_MSP = "UMBRELLA_MSP"


@dataclass(frozen=True, slots=True)
class LoanRequest:
    product_code: str
    amount_rub: int
    term_months: int
    collateral_value_rub: int = 0

    @classmethod
    def from_form(cls, form: Mapping[str, Any]) -> "LoanRequest":
        collateral = form.get("collateral") or {}
        return cls(
            product_code=form["product_code"],
            amount_rub=int(form["amount_rub"]),
            term_months=int(form["term_months"]),
            collateral_value_rub=int(collateral.get("value_rub") or 0),
        )


@dataclass(frozen=True, slots=True)
class FactorContribution:
    factor: str
    value: float | str | None
    points: float
    max_points: float
    reason_code: str | None = None


@dataclass(frozen=True, slots=True)
class ScoreResult:
    score: int
    grade: str
    pd: float
    model_version: str
    factors: list[FactorContribution] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)
    skipped: bool = False  # True, если сработал стоп-фактор и баллы не считали
    challenger: "ScoreResult | None" = None  # вторая модель для сравнения, на решение не влияет

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class OfferTerms:
    kind: OfferKind
    product_code: str
    amount_rub: int
    term_months: int
    rate_pct: float
    monthly_payment_rub: int
    overpayment_rub: int
    umbrella_guarantee: bool = False


@dataclass(frozen=True, slots=True)
class InfoRequestDraft:
    what: str
    kind: str  # DOCUMENT или TEXT
    due_in_days: int
    reason_code: str


@dataclass(frozen=True, slots=True)
class Decision:
    """Для MANUAL_REVIEW в recommendation и offers — что советует движок андеррайтеру."""

    outcome: Outcome
    reason_codes: list[str]
    policy_version: str
    offers: list[OfferTerms] = field(default_factory=list)
    stop_factors: list[str] = field(default_factory=list)
    recommendation: Outcome | None = None
    info_request: InfoRequestDraft | None = None
    limit_rub: int | None = None
    decided_by: str = "AUTO"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _offer(
    kind: OfferKind,
    product_code: str,
    amount_rub: int,
    term_months: int,
    rate_pct: float,
    *,
    umbrella: bool = False,
) -> OfferTerms:
    return OfferTerms(
        kind=kind,
        product_code=product_code,
        amount_rub=amount_rub,
        term_months=term_months,
        rate_pct=rate_pct,
        monthly_payment_rub=calc.annuity(amount_rub, term_months, rate_pct),
        overpayment_rub=calc.overpayment(amount_rub, term_months, rate_pct),
        umbrella_guarantee=umbrella,
    )


# Решение принимает v1 (экспертные баллы). v2 считается рядом как challenger: видно, как бы она
# оценила заявку, но на решение она не влияет — обучена на синтетике (docs/risk-model.md).
CHAMPION_MODEL = "scorecard-v1"
CHALLENGER_MODEL = "scorecard-v2"
MODELS = (CHAMPION_MODEL, CHALLENGER_MODEL)


def debt_load_for(features: Features, request: LoanRequest, policy: Mapping[str, Any] = POLICY_V1) -> float:
    """Нагрузку считаем по ставке «от»: рейтинга на этом шаге ещё нет."""
    product = get_product(request.product_code)
    rate = product_rate_pct(product, "A", policy)
    return debt_load(features, request.amount_rub, request.term_months, rate)


def _score_with(model: str, features: Features, load: float) -> ScoreResult:
    if model == CHAMPION_MODEL:
        points = scorecard.score_factors(features, load)
        total = sum(p.points for p in points)
        grade = scorecard.grade_for(total)
        pd = scorecard.GRADE_PD[grade]
    elif model == CHALLENGER_MODEL:
        points = scorecard_v2.score_factors(features, load)
        total = sum(p.points for p in points)
        grade = scorecard_v2.grade_for(total)
        pd = round(scorecard_v2.pd_for(total), 4)
    else:
        raise ValueError(f"Неизвестная модель {model!r}, есть: {', '.join(MODELS)}")
    return ScoreResult(
        score=total,
        grade=grade,
        pd=pd,
        model_version=model,
        factors=[
            FactorContribution(p.factor, p.value, p.points, p.max_points, p.reason_code) for p in points
        ],
        reason_codes=scorecard.reason_codes(points),
    )


def score(
    features: Features,
    request: LoanRequest,
    policy: Mapping[str, Any] = POLICY_V1,
    *,
    model: str = CHAMPION_MODEL,
    challenger: bool = True,
) -> ScoreResult:
    """Балл, рейтинг и PD. При стоп-факторе баллы не считаем — сразу отказ."""
    stops = stop_factors(features, policy)
    if stops:
        return ScoreResult(
            score=0,
            grade="E",
            pd=scorecard.GRADE_PD["E"],
            model_version=model,
            reason_codes=stops,
            skipped=True,
        )

    load = debt_load_for(features, request, policy)
    result = _score_with(model, features, load)
    if challenger and model == CHAMPION_MODEL:
        result = replace(result, challenger=_score_with(CHALLENGER_MODEL, features, load))
    return result


def _automatic(
    features: Features,
    request: LoanRequest,
    result: ScoreResult,
    policy: Mapping[str, Any],
) -> tuple[Outcome, list[OfferTerms], list[str], int]:
    """Одобрить, предложить другие условия или отказать."""
    grade = result.grade
    product = get_product(request.product_code)
    params = product["risk_params"]
    reasons = result.reason_codes[: policy["max_client_reasons"]]
    if grade == "E":
        return Outcome.REJECTED, [], reasons, 0

    collateral_covers = request.collateral_value_rub >= request.amount_rub > 0
    rate = product_rate_pct(product, grade, policy, collateral_covers=collateral_covers)
    grade_ok = grade in params["allowed_grades"]
    age_ok = features.business_age_months >= product["min_business_age_months"]
    limit = 0
    if grade_ok and age_ok:
        limit = credit_limit(
            product,
            features,
            grade,
            request.term_months,
            rate,
            policy,
            collateral_value_rub=request.collateral_value_rub,
        )
        if request.amount_rub <= limit:
            offer = _offer(
                OfferKind.REQUESTED, product["code"], request.amount_rub, request.term_months, rate
            )
            return Outcome.APPROVED, [offer], [], limit

    offers: list[OfferTerms] = []
    smaller = round_down(limit, policy)
    if grade_ok and age_ok and smaller >= product["min_amount_rub"]:
        offers.append(_offer(OfferKind.SMALLER_AMOUNT, product["code"], smaller, request.term_months, rate))
        if request.term_months < product["max_term_months"]:
            longer = product["max_term_months"]
            offers.append(_offer(OfferKind.LONGER_TERM, product["code"], smaller, longer, rate))

    if (
        grade_ok
        and age_ok
        and not params.get("collateral_required")
        and umbrella_allowed(features, grade, policy)
    ):
        term = product["max_term_months"]
        boost = 1 / (1 - policy["umbrella"]["share"])
        umbrella_limit = credit_limit(product, features, grade, term, rate, policy, turnover_boost=boost)
        if request.amount_rub <= umbrella_limit:
            offers.append(
                _offer(OfferKind.UMBRELLA_MSP, product["code"], request.amount_rub, term, rate, umbrella=True)
            )

    if not offers:
        offers = _other_products(features, request, grade, policy)

    if not offers:
        if not age_ok:
            reasons = ["BUSINESS_AGE_SHORT", *[r for r in reasons if r != "BUSINESS_AGE_SHORT"]]
        return Outcome.REJECTED, [], reasons[: policy["max_client_reasons"]], limit
    return Outcome.COUNTER_OFFER, offers[:3], reasons, limit


def _other_products(
    features: Features, request: LoanRequest, grade: str, policy: Mapping[str, Any]
) -> list[OfferTerms]:
    """Если запрошенный продукт не подошёл — ищем другой, где сумма больше."""
    offers = []
    for code in ("EXPRESS", "CREDIT_LINE", "OVERDRAFT"):
        product = get_product(code)
        params = product["risk_params"]
        if code == request.product_code or grade not in params["allowed_grades"]:
            continue
        if features.business_age_months < product["min_business_age_months"]:
            continue
        term = min(max(request.term_months, product["min_term_months"]), product["max_term_months"])
        rate = product_rate_pct(product, grade, policy)
        limit = credit_limit(product, features, grade, term, rate, policy)
        amount = min(round_down(limit, policy), request.amount_rub)
        if amount >= product["min_amount_rub"]:
            offers.append(_offer(OfferKind.OTHER_PRODUCT, code, amount, term, rate))
    offers.sort(key=lambda o: o.amount_rub, reverse=True)
    return offers[:1]


def decide(
    features: Features,
    request: LoanRequest,
    result: ScoreResult,
    policy: Mapping[str, Any] = POLICY_V1,
    *,
    answered_info_requests: Collection[str] = (),
) -> Decision:
    """answered_info_requests — на что клиент уже ответил; второй раз не спрашиваем."""
    version = policy["version"]
    max_reasons = policy["max_client_reasons"]

    stops = stop_factors(features, policy)
    if stops:
        reasons = stops + [code for code in negative_info(features) if code not in stops]
        return Decision(Outcome.REJECTED, reasons[:max_reasons], version, stop_factors=stops)

    if features.turnover_mismatch > policy["turnover_mismatch_info_request"]:
        if BANK_STATEMENT_6M not in answered_info_requests:
            draft = InfoRequestDraft(
                what=BANK_STATEMENT_6M,
                kind="DOCUMENT",
                due_in_days=policy["info_request_due_days"],
                reason_code="TURNOVER_MISMATCH",
            )
            return Decision(Outcome.INFO_REQUESTED, ["TURNOVER_MISMATCH"], version, info_request=draft)

    outcome, offers, reasons, limit = _automatic(features, request, result, policy)

    # к андеррайтеру: данные не сходятся, сумма больше 10 млн или рейтинг D
    manual_reasons = []
    if features.turnover_mismatch > policy["turnover_mismatch_info_request"]:
        manual_reasons.append("TURNOVER_MISMATCH")
    if features.data_unreliable:
        manual_reasons.append("DATA_UNRELIABLE")
    borderline = outcome != Outcome.REJECTED and result.grade == "D"
    if outcome != Outcome.REJECTED:
        product = get_product(request.product_code)
        if request.amount_rub > product["risk_params"]["auto_decision_limit_rub"]:
            manual_reasons.append("AMOUNT_OVER_AUTO_LIMIT")
    if borderline:
        manual_reasons.extend(r for r in result.reason_codes if r not in manual_reasons)

    if manual_reasons or borderline:
        return Decision(
            Outcome.MANUAL_REVIEW,
            manual_reasons[:max_reasons],
            version,
            offers=offers,
            recommendation=outcome,
            limit_rub=limit,
        )
    return Decision(outcome, reasons, version, offers=offers, limit_rub=limit)
