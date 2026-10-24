"""Синтетика, scorecard v2, политика в yaml и демо-компании для моков."""

import json
from pathlib import Path

import pytest
import yaml

from app.policy import default_params
from risk import scorecard_v2
from risk.api import CHALLENGER_MODEL, LoanRequest, decide, score
from risk.features import build_features
from risk.policy import POLICY_V1
from risk.synth import AS_OF, dataset
from shared.validators import is_valid_inn, is_valid_ogrn, is_valid_ogrnip

ROOT = Path(__file__).resolve().parents[2]


def gini(scores: list[int], defaults: list[bool]) -> float:
    pairs = [(s, d) for s, d in zip(scores, defaults, strict=True)]
    goods = [s for s, d in pairs if not d]
    bads = [s for s, d in pairs if d]
    wins = sum((g > b) + (g == b) / 2 for g in goods for b in bads)
    return 2 * wins / (len(goods) * len(bads)) - 1


def test_synthetic_data_is_reproducible() -> None:
    first = dataset(50, seed=11)
    again = dataset(50, seed=11)

    assert first == again
    assert first != dataset(50, seed=12)


def test_synthetic_default_rate_is_realistic() -> None:
    rows = dataset(3000, seed=5)
    rate = sum(r.default for r in rows) / len(rows)

    assert 0.04 < rate < 0.09


@pytest.fixture(scope="module")
def fresh_sample():
    # Выборка с другим seed — её модель при обучении не видела.
    return dataset(1500, seed=777)


@pytest.mark.parametrize(("model", "min_gini"), [("scorecard-v1", 0.6), (CHALLENGER_MODEL, 0.6)])
def test_models_rank_defaults(fresh_sample, model: str, min_gini: float) -> None:
    scores = [score(s.features, s.request, model=model, challenger=False).score for s in fresh_sample]

    assert gini(scores, [s.default for s in fresh_sample]) > min_gini


def test_v2_pd_matches_observed_default_rate(fresh_sample) -> None:
    results = [score(s.features, s.request, model=CHALLENGER_MODEL) for s in fresh_sample]
    predicted = sum(r.pd for r in results) / len(results)
    observed = sum(s.default for s in fresh_sample) / len(fresh_sample)

    assert abs(predicted - observed) < 0.02


def test_v2_model_file_is_consistent() -> None:
    model = scorecard_v2.load()
    cutoffs = [c for _, c in model["grade_cutoffs"]]

    assert model["model_version"] == CHALLENGER_MODEL
    assert cutoffs == sorted(cutoffs, reverse=True)
    for factor in model["factors"]:
        if factor["type"] == "numerical":
            assert factor["splits"] == sorted(factor["splits"])
            assert len(factor["bins"]) == len(factor["splits"]) + 1
        else:
            assert len(factor["bins"]) == len(factor["groups"])
    # Чем выше балл, тем ниже PD.
    assert scorecard_v2.pd_for(650) < scorecard_v2.pd_for(550) < scorecard_v2.pd_for(450)


def test_v2_report_matches_model() -> None:
    report = json.loads((ROOT / "risk" / "models" / "scorecard_v2_report.json").read_text(encoding="utf-8"))

    assert report["metrics"][CHALLENGER_MODEL]["gini_test"] > 0.6
    assert all(report["monotonic"][name] in (True, "categorical") for name in report["monotonic"])


def test_policy_comes_from_yaml_and_backend_accepts_it() -> None:
    raw = yaml.safe_load((ROOT / "policy" / "v1.yaml").read_text(encoding="utf-8"))

    assert raw == POLICY_V1
    assert default_params() == {k: v for k, v in POLICY_V1.items() if k != "version"}


COMPANIES = yaml.safe_load((ROOT / "data" / "companies.yaml").read_text(encoding="utf-8"))["companies"]


def test_demo_companies_have_valid_requisites() -> None:
    personas = yaml.safe_load((ROOT / "data" / "personas.yaml").read_text(encoding="utf-8"))["personas"]

    assert len(COMPANIES) >= 30
    assert len({c["inn"] for c in COMPANIES}) == len(COMPANIES)
    assert not {c["inn"] for c in COMPANIES} & {p["inn"] for p in personas}
    for c in COMPANIES:
        assert is_valid_inn(c["inn"]), c["id"]
        egrul = c["egrul"]
        assert (
            is_valid_ogrnip(egrul["ogrnip"]) if c["egrul"]["type"] == "IE" else is_valid_ogrn(egrul["ogrn"])
        )


@pytest.mark.parametrize("company", COMPANIES, ids=[c["id"] for c in COMPANIES])
def test_demo_companies_expected_outcome(company: dict) -> None:
    # Если поменяли модель или политику — перегенерируйте: python -m risk.synth companies
    app = company["application"]
    form = {
        "product_code": app["product"],
        "amount_rub": app["amount"],
        "term_months": app["term_months"],
        "declared_monthly_revenue_rub": app["declared_monthly_revenue"],
        "collateral": {"value_rub": app["collateral"]["value"]} if app.get("collateral") else None,
        "consents": {"bki": {"given": True}},
    }
    features = build_features(company, form, AS_OF)
    request = LoanRequest.from_form(form)
    result = score(features, request)
    decision = decide(features, request, result)

    assert (result.score, result.grade, str(decision.outcome)) == (
        company["expected"]["score"],
        company["expected"]["rating"],
        company["expected"]["decision"],
    )
