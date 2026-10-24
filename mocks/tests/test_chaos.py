import os

os.environ["MOCK_LATENCY_MS_MAX"] = "0"

import time  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import chaos, personas  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)
INN = next(iter(personas.load()))


@pytest.fixture(autouse=True)
def _healthy_sources():
    chaos.reset()
    yield
    chaos.reset()


def test_bki_down_then_recovers() -> None:
    body = {"inn": INN, "consent_id": "c-1"}
    assert client.post("/admin/chaos", json={"source": "BKI"}).status_code == 200

    assert client.post("/bki/report", json=body).status_code == 503
    assert client.get(f"/egrul/{INN}").status_code == 200  # остальные источники живы
    assert client.get("/admin/chaos").json()["BKI"]["injected_errors"] == 1

    client.delete("/admin/chaos")
    assert client.post("/bki/report", json=body).status_code == 200


def test_slow_source_adds_latency() -> None:
    client.post("/admin/chaos", json={"source": "EGRUL", "error_rate": 0, "latency_ms": 300})
    started = time.monotonic()
    assert client.get(f"/egrul/{INN}").status_code == 200
    assert time.monotonic() - started >= 0.3


def test_all_sources_including_abs() -> None:
    client.post("/admin/chaos", json={"source": "ALL"})
    assert client.get(f"/fssp/{INN}").status_code == 503
    loan = {"application_id": "app-chaos", "inn": INN, "amount_rub": 1_000_000}
    assert client.post("/abs/loans", json=loan).status_code == 503


def test_error_rate_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOCK_ERROR_RATE", "1")
    chaos.reset()
    assert client.get(f"/pb/{INN}").status_code == 503
    monkeypatch.setenv("MOCK_ERROR_RATE", "0")
    chaos.reset()
    assert client.get(f"/pb/{INN}").status_code == 200


def test_unknown_source_and_bad_rate_are_422() -> None:
    assert client.post("/admin/chaos", json={"source": "NOPE"}).status_code == 422
    assert client.post("/admin/chaos", json={"source": "BKI", "error_rate": 2}).status_code == 422


def test_access_log_has_correlation_id_and_masked_inn(caplog: pytest.LogCaptureFixture) -> None:
    import logging

    caplog.set_level(logging.INFO)
    client.get(f"/egrul/{INN}", headers={"X-Correlation-Id": "cid-7"})
    record = next(r for r in caplog.records if r.name == "mocks.access")
    assert record.correlation_id == "cid-7" and INN not in record.path and record.status == 200
