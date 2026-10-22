"""Golden-тесты: каждая персона из data/personas.yaml получает ожидаемые балл, рейтинг и исход."""

from datetime import date

import pytest

from app import seed
from app.pipeline import risk
from app.policy import PolicyParams
from risk.products import PRODUCTS

PRODUCTS_BY_CODE = {p["code"]: p for p in PRODUCTS}
PERSONAS = {p["id"]: p for p in seed.load_personas(seed.personas_path())}
TODAY = date(2026, 10, 23)
POLICY = PolicyParams().model_dump()
KEY_RATE = POLICY["key_rate_pct"]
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


def run(persona: dict, extra_turnover: int = 0):
    a = persona["application"]
    application = {
        "amount_rub": a["amount"],
        "term_months": a["term_months"],
        "declared_monthly_revenue_rub": a["declared_monthly_revenue"],
        "collateral": a.get("collateral"),
    }
    product = PRODUCTS_BY_CODE[a["product"]]
    sources = {code: persona[key] for code, key in SOURCE_KEYS.items()}
    features = risk.build_features(
        application, sources, product, key_rate_pct=KEY_RATE, today=TODAY, extra_turnover_rub=extra_turnover
    )
    score = risk.score(features)
    return score, risk.decide(application, features, score, product, policy=POLICY)


@pytest.mark.parametrize("pid", ["green", "yellow", "manual"])
def test_score_and_grade(pid: str) -> None:
    expected = PERSONAS[pid]["expected"]
    score, _ = run(PERSONAS[pid])
    assert (score.score, score.grade) == (expected["score"], expected["rating"])


def test_green_approved() -> None:
    _, decision = run(PERSONAS["green"])
    assert decision.outcome == "APPROVED"
    assert decision.reason_codes == []
    assert [(o.kind, o.amount_rub, o.term_months) for o in decision.offers] == [("REQUESTED", 3_000_000, 24)]


def test_yellow_counter_offers() -> None:
    persona = PERSONAS["yellow"]
    _, decision = run(persona)
    assert decision.outcome == "COUNTER_OFFER"
    assert set(decision.reason_codes) == set(persona["expected"]["reason_codes"])
    expected = [
        (o["amount"], o["term_months"], o.get("guarantee") == "UMBRELLA_MSP")
        for o in persona["expected"]["counter_offers"]
    ]
    assert [(o.amount_rub, o.term_months, o.umbrella_guarantee) for o in decision.offers] == expected


def test_info_request_then_approved_after_answer() -> None:
    persona = PERSONAS["info_request"]
    _, first = run(persona)
    assert first.outcome == "INFO_REQUESTED"
    assert first.reason_codes == ["TURNOVER_MISMATCH"]
    assert first.info_request is not None

    extra = persona["info_request"]["client_answer"]["additional_monthly_turnover"]
    score, second = run(persona, extra_turnover=extra)
    assert (score.score, score.grade) == (
        persona["expected"]["score_after_answer"],
        persona["expected"]["rating"],
    )
    assert second.outcome == "APPROVED"


def test_manual_review_keeps_engine_recommendation() -> None:
    _, decision = run(PERSONAS["manual"])
    assert decision.outcome == "MANUAL_REVIEW"
    assert decision.reason_codes == ["AMOUNT_OVER_AUTO_LIMIT"]
    assert decision.recommendation is not None and decision.recommendation.outcome == "APPROVED"


def test_red_rejected_by_stop_factor() -> None:
    persona = PERSONAS["red"]
    score, decision = run(persona)
    assert score.skipped
    assert decision.outcome == "REJECTED"
    assert decision.stop_factors[0] == persona["expected"]["stop_factor"]
    assert set(decision.reason_codes) == set(persona["expected"]["reason_codes"])
    assert decision.retry_days


def test_reason_codes_exist_in_copy() -> None:
    copy = __import__("json").loads(
        (seed.DEFAULT_PERSONAS_PATH.parents[1] / "copy" / "ru.json").read_text("utf-8")
    )
    for pid in PERSONAS:
        _, decision = run(PERSONAS[pid])
        assert set(decision.reason_codes) <= set(copy["reason_codes"]), pid
