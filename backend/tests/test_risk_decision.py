"""Каждая персона из data/personas.yaml получает свой ожидаемый балл и решение — на обеих моделях."""

import json
from dataclasses import replace
from datetime import date
from typing import Any

import pytest

from app import seed
from risk.api import BANK_STATEMENT_6M, CHALLENGER_MODEL, LoanRequest, OfferKind, Outcome, decide, score
from risk.features import Features, build_features
from risk.policy import POLICY_V1

PERSONAS = {p["id"]: p for p in seed.load_personas(seed.personas_path())}
# фиксированная дата, чтобы срок бизнеса не менялся от дня запуска
AS_OF = date(2026, 10, 26)


def application_form(persona: dict[str, Any]) -> dict[str, Any]:
    app = persona["application"]
    collateral = app.get("collateral")
    return {
        "product_code": app["product"],
        "amount_rub": app["amount"],
        "term_months": app["term_months"],
        "declared_monthly_revenue_rub": app["declared_monthly_revenue"],
        "collateral": {"type": collateral["type"], "value_rub": collateral["value"]} if collateral else None,
        "consents": {"bki": {"given": True}},
    }


def run(
    persona_id: str, extra_turnover_rub: int = 0, answered: tuple[str, ...] = (), model: str = "scorecard-v1"
):
    persona = PERSONAS[persona_id]
    form = application_form(persona)
    features = build_features(persona, form, AS_OF, extra_turnover_rub=extra_turnover_rub)
    request = LoanRequest.from_form(form)
    result = score(features, request, model=model)
    return features, request, result, decide(features, request, result, answered_info_requests=answered)


def test_green_auto_approved() -> None:
    expected = PERSONAS["green"]["expected"]
    _, _, result, decision = run("green")

    assert (result.score, result.grade) == (expected["score"], expected["rating"])
    assert decision.outcome == Outcome.APPROVED
    assert decision.reason_codes == expected["reason_codes"]
    [offer] = decision.offers
    assert (offer.kind, offer.amount_rub, offer.term_months) == (OfferKind.REQUESTED, 3_000_000, 24)


def test_yellow_counter_offers() -> None:
    expected = PERSONAS["yellow"]["expected"]
    _, _, result, decision = run("yellow")

    assert (result.score, result.grade) == (expected["score"], expected["rating"])
    assert decision.outcome == Outcome.COUNTER_OFFER
    assert decision.reason_codes == expected["reason_codes"]
    got = [(o.amount_rub, o.term_months, o.umbrella_guarantee) for o in decision.offers]
    want = [
        (o["amount"], o["term_months"], o.get("guarantee") == "UMBRELLA_MSP")
        for o in expected["counter_offers"]
    ]
    assert got == want
    assert [o.kind for o in decision.offers] == [
        OfferKind.SMALLER_AMOUNT,
        OfferKind.LONGER_TERM,
        OfferKind.UMBRELLA_MSP,
    ]


def test_info_request_then_approved() -> None:
    persona = PERSONAS["info_request"]
    expected = persona["expected"]

    _, _, _, first = run("info_request")
    assert first.outcome == expected["first_pass"]["decision"]
    assert first.reason_codes == expected["first_pass"]["reason_codes"]
    assert first.info_request is not None and first.info_request.what == BANK_STATEMENT_6M

    extra = persona["info_request"]["client_answer"]["additional_monthly_turnover"]
    _, _, result, second = run("info_request", extra_turnover_rub=extra, answered=(BANK_STATEMENT_6M,))
    assert (result.score, result.grade) == (expected["score_after_answer"], expected["rating"])
    assert second.outcome == Outcome.APPROVED


def test_info_request_not_repeated() -> None:
    # ответил, но обороты так и не сошлись — отдаём андеррайтеру
    _, _, _, decision = run("info_request", answered=(BANK_STATEMENT_6M,))

    assert decision.outcome == Outcome.MANUAL_REVIEW
    assert "TURNOVER_MISMATCH" in decision.reason_codes


def test_manual_review_over_auto_limit() -> None:
    expected = PERSONAS["manual"]["expected"]
    _, _, result, decision = run("manual")

    assert (result.score, result.grade) == (expected["score"], expected["rating"])
    assert decision.outcome == Outcome.MANUAL_REVIEW
    assert decision.reason_codes == expected["reason_codes"]
    assert decision.recommendation == expected["final_decision"]
    assert decision.offers[0].amount_rub == 25_000_000


def test_red_rejected_by_stop_factor() -> None:
    expected = PERSONAS["red"]["expected"]
    _, _, result, decision = run("red")

    assert result.skipped
    assert decision.outcome == Outcome.REJECTED
    assert decision.stop_factors == [expected["stop_factor"]]
    assert decision.reason_codes == expected["reason_codes"]
    assert decision.offers == []


@pytest.mark.parametrize("persona_id", list(PERSONAS))
def test_decision_reproducible_from_snapshot(persona_id: str) -> None:
    features, request, result, decision = run(persona_id)
    snapshot = json.loads(json.dumps(features.to_dict()))
    restored = Features.from_dict(snapshot)

    assert restored == features
    assert score(restored, request) == result
    assert decide(restored, request, result) == decision


@pytest.mark.parametrize("persona_id", list(PERSONAS))
def test_results_serialize_to_json(persona_id: str) -> None:
    _, _, result, decision = run(persona_id)
    payload = json.loads(json.dumps({"score": result.to_dict(), "decision": decision.to_dict()}))

    assert payload["decision"]["policy_version"] == POLICY_V1["version"]
    assert payload["score"]["model_version"] == "scorecard-v1"


def test_factor_points_sum_to_score() -> None:
    _, _, result, _ = run("yellow")

    assert sum(f.points for f in result.factors) == result.score
    assert sum(f.max_points for f in result.factors) == 500


def test_missing_consent_is_stop_factor() -> None:
    features, request, _, _ = run("green")
    features = replace(features, bki_consent=False)
    result = score(features, request)

    assert result.skipped
    assert decide(features, request, result).stop_factors == ["CONSENT_MISSING"]


def test_grade_e_rejected() -> None:
    features, request, _, _ = run("yellow")
    weak = replace(
        features, tax_debt_rub=100_000, fssp_proceedings=1, bki_inquiries_30d=9, lawsuits_sum_rub=5_000_000
    )
    result = score(weak, request)

    assert result.grade == "E"
    decision = decide(weak, request, result)
    assert decision.outcome == Outcome.REJECTED
    assert decision.reason_codes == result.reason_codes[:3]


def test_build_features_requires_all_sources() -> None:
    persona = dict(PERSONAS["green"])
    del persona["bki"]

    with pytest.raises(KeyError, match="bki"):
        build_features(persona, application_form(persona), AS_OF)


# Scorecard v2 решение не принимает (challenger), но фиксируем её исходы: после переобучения
# сразу видно, что поменялось. «Жёлтую» v2 считает рискованнее (рейтинг D) и отдала бы
# андеррайтеру — поэтому v2 и не champion, пока политику не пересчитали (docs/risk-model.md).
V2_EXPECTED = {
    "green": (Outcome.APPROVED, None),
    "yellow": (Outcome.MANUAL_REVIEW, Outcome.COUNTER_OFFER),
    "info_request": (Outcome.INFO_REQUESTED, None),
    "manual": (Outcome.MANUAL_REVIEW, Outcome.APPROVED),
    "red": (Outcome.REJECTED, None),
}


@pytest.mark.parametrize("persona_id", list(V2_EXPECTED))
def test_v2_golden_outcomes(persona_id: str) -> None:
    _, _, result, decision = run(persona_id, model=CHALLENGER_MODEL)

    assert result.model_version == CHALLENGER_MODEL
    assert (decision.outcome, decision.recommendation) == V2_EXPECTED[persona_id]


def test_v2_info_request_then_approved() -> None:
    extra = PERSONAS["info_request"]["info_request"]["client_answer"]["additional_monthly_turnover"]
    _, _, _, decision = run(
        "info_request", extra_turnover_rub=extra, answered=(BANK_STATEMENT_6M,), model=CHALLENGER_MODEL
    )
    assert decision.outcome == Outcome.APPROVED


@pytest.mark.parametrize("persona_id", ["green", "yellow", "info_request", "manual"])
def test_challenger_attached_but_does_not_decide(persona_id: str) -> None:
    features, request, result, decision = run(persona_id)

    assert result.challenger is not None and result.challenger.model_version == CHALLENGER_MODEL
    assert decide(features, request, replace(result, challenger=None)) == decision
