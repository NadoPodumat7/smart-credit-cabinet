import os

os.environ["MOCK_LATENCY_MS_MAX"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from app import personas  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def inn_is_valid(inn: str) -> bool:
    """Контрольные суммы ИНН юрлица (10 цифр) и ИП (12 цифр)."""

    def check(digits: str, weights: list[int]) -> int:
        return sum(int(d) * w for d, w in zip(digits, weights, strict=False)) % 11 % 10

    if not inn.isdigit():
        return False
    if len(inn) == 10:
        return check(inn[:9], [2, 4, 10, 3, 5, 9, 4, 6, 8]) == int(inn[9])
    if len(inn) == 12:
        n11 = check(inn[:10], [7, 2, 4, 10, 3, 5, 9, 4, 6, 8])
        n12 = check(inn[:11], [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8])
        return n11 == int(inn[10]) and n12 == int(inn[11])
    return False


def test_personas_have_valid_inn() -> None:
    for inn in personas.load():
        assert inn_is_valid(inn), inn


def test_egrul_known_inn() -> None:
    inn = next(iter(personas.load()))
    response = client.get(f"/egrul/{inn}")
    assert response.status_code == 200
    assert response.json()["inn"] == inn


def test_unknown_inn_is_404() -> None:
    assert client.get("/egrul/0000000000").status_code == 404


def test_abs_loans_idempotent_by_application() -> None:
    inn = next(iter(personas.load()))
    body = {"application_id": "app-1", "inn": inn, "amount_rub": 1_000_000}
    first = client.post("/abs/loans", json=body).json()
    again = client.post("/abs/loans", json=body).json()
    assert first["loan_id"] == again["loan_id"]
    other = client.post("/abs/loans", json={**body, "application_id": "app-2"}).json()
    assert other["loan_id"] != first["loan_id"]


def test_statement_analysis_uses_persona_answer() -> None:
    persona = next(p for p in personas.load().values() if p.get("info_request"))
    expected = persona["info_request"]["client_answer"]["additional_monthly_turnover"]
    r = client.post("/statements/analyze", json={"inn": persona["inn"], "document_id": "d-1"})
    assert r.status_code == 200
    assert r.json()["additional_monthly_turnover"] == expected


def test_bki_requires_consent() -> None:
    inn = next(iter(personas.load()))
    assert client.post("/bki/report", json={"inn": inn}).status_code == 403
    ok = client.post("/bki/report", json={"inn": inn, "consent_id": "c-1"})
    assert ok.status_code == 200


def test_synthetic_companies_are_served() -> None:
    synthetic = [p for p in personas.load().values() if str(p.get("id", "")).startswith("synth-")]
    assert len(synthetic) >= 30
    response = client.get(f"/egrul/{synthetic[0]['inn']}")
    assert response.status_code == 200
    assert response.json()["name"] == synthetic[0]["egrul"]["name"]
