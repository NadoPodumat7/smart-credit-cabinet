"""Сквозные сценарии TS-01…TS-07 через HTTP API. Каждый ответ сверяется со схемой backend/openapi.yaml.

Внешние источники — фейк на data/personas.yaml, воркер прогоняется синхронно (drain()).
"""

import json
import logging
import re
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker
from tests.fakes import FakeSources

from app import seed, worker
from app.config import settings
from app.db import get_session_factory
from app.main import app
from app.models import Application, OutboxEvent, User, UserRole, utcnow
from app.pipeline.sources import get_sources
from app.security import hash_password
from risk.policy import POLICY_V1

SPEC = yaml.safe_load((Path(__file__).resolve().parents[1] / "openapi.yaml").read_text(encoding="utf-8"))
PERSONAS = {p["id"]: p for p in seed.load_personas(seed.personas_path())}
PASSWORD = "demo-test"


def check(schema: str, body: Any) -> Any:
    """Ответ соответствует схеме из спеки — контрактный тест."""
    validator = Draft202012Validator(
        {"components": SPEC["components"], "$ref": f"#/components/schemas/{schema}"}
    )
    errors = [f"{list(e.path)}: {e.message[:200]}" for e in validator.iter_errors(body)]
    assert not errors, f"{schema}: {errors[:5]}"
    return body


def check_problem(response, status: int, code: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    body = check("Problem", response.json())
    assert body["code"] == code, body
    return body


class Api:
    def __init__(self, client: TestClient, factory: sessionmaker, sources: FakeSources) -> None:
        self.client, self.factory, self.sources = client, factory, sources

    def login(self, login: str) -> dict[str, str]:
        r = self.client.post("/auth/login", json={"login": login, "password": PASSWORD})
        assert r.status_code == 200, r.text
        check("Token", r.json())
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def drain(self) -> None:
        """Воркер до тишины: события outbox и сработавшие таймеры."""
        for _ in range(50):
            if worker.run_once(self.factory, self.sources) == 0:
                return
        raise AssertionError("воркер не успокоился")

    def get(self, headers, app_id) -> dict:
        r = self.client.get(f"/applications/{app_id}", headers=headers)
        assert r.status_code == 200, r.text
        return check("Application", r.json())

    def submit_persona(self, pid: str, headers: dict) -> dict:
        a = PERSONAS[pid]["application"]
        form = {
            "product_code": a["product"],
            "amount_rub": a["amount"],
            "term_months": a["term_months"],
            "purpose": a["purpose"],
            "goal": "working",
            "declared_monthly_revenue_rub": a["declared_monthly_revenue"],
            "current_loans_payment_rub": PERSONAS[pid]["bki"]["current_monthly_payments"],
            "consents": {"bki": {"given": True}, "pd": {"given": True}},
        }
        if a.get("collateral"):
            form["collateral"] = {"type": a["collateral"]["type"], "value_rub": a["collateral"]["value"]}
        r = self.client.post("/applications", json={}, headers=headers)
        assert r.status_code == 201, r.text
        created = check("Application", r.json())
        r = self.client.patch(
            f"/applications/{created['id']}", json={**form, "version": created["version"]}, headers=headers
        )
        assert r.status_code == 200, r.text
        draft = check("Application", r.json())
        r = self.client.post(
            f"/applications/{draft['id']}/submit", json={"version": draft["version"]}, headers=headers
        )
        assert r.status_code == 200, r.text
        return check("Application", r.json())

    def accept_and_sign(self, headers: dict, app_id: str, offer_index: int = 0) -> dict:
        view = self.get(headers, app_id)
        offer = view["decision"]["offers"][offer_index]
        r = self.client.post(
            f"/applications/{app_id}/offers/{offer['id']}/accept",
            json={"version": view["version"]},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        self.drain()
        view = self.get(headers, app_id)
        assert view["status"] == "SIGNING" and "SIGN" in view["available_actions"]
        r = self.client.post(f"/applications/{app_id}/contract/code", headers=headers)
        code = check("SigningCode", r.json())["code"]
        r = self.client.post(
            f"/applications/{app_id}/contract/sign",
            json={"version": view["version"], "code": code},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        self.drain()
        return self.get(headers, app_id)

    def history(self, headers, app_id) -> list[dict]:
        r = self.client.get(f"/applications/{app_id}/history", headers=headers)
        assert r.status_code == 200, r.text
        return [check("StatusTransition", h) for h in r.json()]


@pytest.fixture
def api(migrated_engine: Engine, monkeypatch: pytest.MonkeyPatch):
    factory = sessionmaker(migrated_engine, expire_on_commit=False)
    with factory() as session, session.begin():
        seed.seed(session, list(PERSONAS.values()), PASSWORD)
    sources = FakeSources()
    app.dependency_overrides[get_session_factory] = lambda: factory
    app.dependency_overrides[get_sources] = lambda: sources
    monkeypatch.setattr(settings, "sse_max_seconds", 1)
    with TestClient(app) as client:
        yield Api(client, factory, sources)
    app.dependency_overrides.clear()


def statuses(history: list[dict]) -> list[str]:
    return [h["to"] for h in history]


# --- Вход и справочники ---------------------------------------------------------------------


def test_login_and_me(api: Api) -> None:
    r = api.client.post("/auth/login", json={"login": "client.green", "password": "wrong"})
    check_problem(r, 401, "INVALID_CREDENTIALS")

    headers = api.login("client.green")
    me = check("Me", api.client.get("/me", headers=headers).json())
    assert me["role"] == "CLIENT"
    assert me["organization"]["inn"] == PERSONAS["green"]["inn"]


def test_no_token_is_401_with_correlation_id(api: Api) -> None:
    r = api.client.get("/applications", headers={"X-Correlation-Id": "req-7"})
    body = check_problem(r, 401, "UNAUTHORIZED")
    assert r.headers["X-Correlation-Id"] == "req-7" and body["correlation_id"] == "req-7"


def test_products_and_calculator(api: Api) -> None:
    headers = api.login("client.green")
    products = [check("Product", p) for p in api.client.get("/products", headers=headers).json()]
    assert {p["code"] for p in products} == {"EXPRESS", "OVERDRAFT", "CREDIT_LINE", "DEVELOPMENT"}

    r = api.client.post(
        "/products/EXPRESS/calculate", json={"amount_rub": 3_000_000, "term_months": 24}, headers=headers
    )
    calc = check("Calculation", r.json())
    assert len(calc["schedule"]) == 24 and calc["schedule"][-1]["balance_rub"] == 0

    r = api.client.post(
        "/products/EXPRESS/calculate", json={"amount_rub": 99_000_000, "term_months": 24}, headers=headers
    )
    body = check_problem(r, 422, "VALIDATION_ERROR")
    assert body["errors"] == [
        {"field": "amount_rub", "code": "AMOUNT_ABOVE_MAX", "params": {"max": 10_000_000}}
    ]


def test_company_lookup(api: Api) -> None:
    headers = api.login("client.green")
    r = api.client.get(f"/companies/{PERSONAS['yellow']['inn']}", headers=headers)
    company = check("Company", r.json())
    assert company["type"] == "IE" and company["source"] == "EGRIP"

    body = check_problem(api.client.get("/companies/7743158810", headers=headers), 422, "VALIDATION_ERROR")
    assert body["errors"][0]["code"] == "INN_CHECKSUM"  # TS-07.1
    check_problem(api.client.get("/companies/9909000011", headers=headers), 404, "NOT_FOUND")


# --- TS-01…TS-06 ----------------------------------------------------------------------------


def test_ts01_green_full_path(api: Api) -> None:
    headers = api.login("client.green")
    created = api.client.post("/applications", json={}, headers=headers).json()
    assert re.fullmatch(r"CR-\d{4}-\d{6}", created["number"])
    assert created["available_actions"] == ["EDIT", "SUBMIT", "CANCEL"]

    submitted = api.submit_persona("green", headers)
    assert submitted["status"] == "SUBMITTED"
    assert submitted["consents"]["bki"]["given"] and submitted["consents"]["bki"]["given_at"]

    api.drain()
    view = api.get(headers, submitted["id"])
    assert view["status"] == "APPROVED"
    assert view["organization"]["name"] == PERSONAS["green"]["egrul"]["name"]
    [offer] = view["decision"]["offers"]
    assert (offer["amount_rub"], offer["term_months"]) == (3_000_000, 24)
    assert view["status_context"]["expires_at"]

    view = api.accept_and_sign(headers, submitted["id"])
    assert view["status"] == "DISBURSED"
    assert view["status_context"]["amount"] == 3_000_000 and view["status_context"]["first_payment_date"]

    history = api.history(headers, submitted["id"])
    assert statuses(history) == PERSONAS["green"]["expected"]["statuses"]  # TS-01 шаг 10: 12 переходов
    contract = check(
        "Contract", api.client.get(f"/applications/{submitted['id']}/contract", headers=headers).json()
    )
    assert contract["disbursement"]["status"] == "DONE"

    # Конвейер не оставил необработанных событий.
    with api.factory() as s:
        assert s.scalars(select(OutboxEvent).where(OutboxEvent.processed_at.is_(None))).first() is None


def test_ts02_yellow_counter_offer(api: Api) -> None:
    headers = api.login("client.yellow")
    app_id = api.submit_persona("yellow", headers)["id"]
    api.drain()
    view = api.get(headers, app_id)
    assert view["status"] == "COUNTER_OFFER"
    expected = PERSONAS["yellow"]["expected"]
    assert [(o["amount_rub"], o["term_months"]) for o in view["decision"]["offers"]] == [
        (o["amount"], o["term_months"]) for o in expected["counter_offers"]
    ]
    assert set(view["decision"]["reason_codes"]) == set(expected["reason_codes"])

    view = api.accept_and_sign(headers, app_id, offer_index=1)  # TS-02 шаг 4: вариант 2
    assert view["status"] == "DISBURSED"
    assert statuses(api.history(headers, app_id)) == expected["statuses"]

    uw = api.login("underwriter")
    dossier = check("Dossier", api.client.get(f"/bank/applications/{app_id}", headers=uw).json())
    assert dossier["score"]["grade"] == "C" and dossier["score"]["score"] == expected["score"]


def test_ts03_info_request_and_answer(api: Api) -> None:
    headers = api.login("client.info")
    app_id = api.submit_persona("info_request", headers)["id"]
    api.drain()
    view = api.get(headers, app_id)
    assert view["status"] == "INFO_REQUESTED"
    assert view["status_context"]["what"] == ["BANK_STATEMENT_6M"]
    [ir] = view["open_info_requests"]
    assert "ANSWER_INFO_REQUEST" in view["available_actions"]

    r = api.client.post(
        f"/applications/{app_id}/documents",
        files={"file": ("statement.pdf", b"%PDF-1.4 demo", "application/pdf")},
        data={"kind": "BANK_STATEMENT", "info_request_id": ir["id"]},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    doc = check("Document", r.json())

    r = api.client.post(
        f"/applications/{app_id}/info-requests/{ir['id']}/response",
        json={"version": view["version"], "document_ids": [doc["id"]]},
        headers=headers,
    )
    assert check("Application", r.json())["status"] == "VALIDATING"
    api.drain()
    assert api.get(headers, app_id)["status"] == "APPROVED"

    history = api.history(headers, app_id)
    back = next(h for h in history if h["from"] == "INFO_REQUESTED")
    assert (back["to"], back["actor"]["type"]) == ("VALIDATING", "CLIENT")  # TS-03 шаг 6

    uw = api.login("underwriter")
    dossier = api.client.get(f"/bank/applications/{app_id}", headers=uw).json()
    assert dossier["score"]["score"] == PERSONAS["info_request"]["expected"]["score_after_answer"]


def test_ts04_manual_review_with_underwriter(api: Api) -> None:
    client_headers = api.login("client.manual")
    app_id = api.submit_persona("manual", client_headers)["id"]
    api.drain()
    view = api.get(client_headers, app_id)
    assert view["status"] == "MANUAL_REVIEW" and view["decision"] is None

    uw = api.login("underwriter")
    queue = check("QueuePage", api.client.get("/bank/queue", headers=uw).json())
    item = next(i for i in queue["items"] if i["id"] == app_id)
    assert item["manual_reason_codes"] == ["AMOUNT_OVER_AUTO_LIMIT"] and item["sla"] == "OK"
    assert "••" in item["organization_inn_masked"]

    dossier = check("Dossier", api.client.get(f"/bank/applications/{app_id}", headers=uw).json())
    assert dossier["recommendation"]["outcome"] == "APPROVED"
    assert dossier["available_actions"] == ["ASSIGN"]
    assert len(dossier["external_checks"]) == 8

    r = api.client.post(
        f"/bank/applications/{app_id}/assign", json={"version": dossier["application"]["version"]}, headers=uw
    )
    dossier = check("Dossier", r.json())
    assert dossier["available_actions"] == ["RELEASE", "DECIDE", "REQUEST_INFO"]

    # Второй андеррайтер не может взять ту же заявку (TS-04 шаг 4).
    with api.factory() as s, s.begin():
        s.add(
            User(
                login="underwriter2",
                full_name="Второй",
                role=UserRole.UNDERWRITER,
                password_hash=hash_password(PASSWORD),
            )
        )
    uw2 = api.login("underwriter2")
    r = api.client.post(
        f"/bank/applications/{app_id}/assign",
        json={"version": dossier["application"]["version"]},
        headers=uw2,
    )
    check_problem(r, 409, "ALREADY_ASSIGNED")

    r = api.client.post(
        f"/bank/applications/{app_id}/info-requests",
        json={
            "version": dossier["application"]["version"],
            "what": "VEHICLE_PASSPORT",
            "kind": "DOCUMENT",
            "comment": "ПТС на технику",
        },
        headers=uw,
    )
    assert r.status_code == 201, r.text
    ir = check("InfoRequest", r.json())

    view = api.get(client_headers, app_id)
    assert view["status"] == "INFO_REQUESTED"
    doc = api.client.post(
        f"/applications/{app_id}/documents",
        files={"file": ("pts.png", b"\x89PNG demo", "image/png")},
        data={"kind": "COLLATERAL_DOC"},
        headers=client_headers,
    ).json()
    r = api.client.post(
        f"/applications/{app_id}/info-requests/{ir['id']}/response",
        json={"version": view["version"], "document_ids": [doc["id"]], "text": "ПТС загружены"},
        headers=client_headers,
    )
    assert r.json()["status"] == "MANUAL_REVIEW"  # ответ возвращает заявку андеррайтеру

    dossier = api.client.get(f"/bank/applications/{app_id}", headers=uw).json()
    offer = {"kind": "REQUESTED", "product_code": "DEVELOPMENT", "amount_rub": 25_000_000, "term_months": 60}
    r = api.client.post(
        f"/bank/applications/{app_id}/decision",
        json={
            "version": dossier["application"]["version"],
            "outcome": "APPROVED",
            "comment": "Залог покрывает сумму",
            "offers": [offer],
        },  # noqa: E501
        headers=uw,
    )
    assert r.status_code == 200, r.text
    dossier = check("Dossier", r.json())
    manual = dossier["decisions"][-1]
    assert (manual["decided_by"], manual["comment"]) == ("MANUAL", "Залог покрывает сумму")

    view = api.get(client_headers, app_id)
    assert view["status"] == "APPROVED"
    assert api.accept_and_sign(client_headers, app_id)["status"] == "DISBURSED"


def test_ts05_red_rejected(api: Api) -> None:
    headers = api.login("client.red")
    app_id = api.submit_persona("red", headers)["id"]
    api.drain()
    view = api.get(headers, app_id)
    expected = PERSONAS["red"]["expected"]
    assert view["status"] == "REJECTED"
    assert set(view["decision"]["reason_codes"]) == set(expected["reason_codes"])
    assert view["status_context"]["retry_days"] > 0
    assert statuses(api.history(headers, app_id)) == expected["statuses"]

    uw = api.login("underwriter")
    dossier = api.client.get(f"/bank/applications/{app_id}", headers=uw).json()
    assert dossier["score"]["skipped"] is True
    assert dossier["decisions"][0]["stop_factors"][0] == expected["stop_factor"]


def test_ts06_chaos_bki_down_then_recovers(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.sources.down.add("BKI")
    api.drain()
    view = api.get(headers, app_id)
    assert view["status"] == "ENRICHMENT_PENDING"
    assert view["status_context"] == {"source": "BKI"}

    uw = api.login("underwriter")
    checks = {
        c["source"]: c
        for c in api.client.get(f"/bank/applications/{app_id}", headers=uw).json()["external_checks"]
    }
    assert checks["BKI"]["status"] == "ERROR" and checks["EGRUL"]["status"] == "OK"

    api.sources.down.clear()
    _fire_timer(api, app_id)
    api.drain()
    assert api.get(headers, app_id)["status"] == "APPROVED"  # без действий клиента


def _fire_timer(api: Api, app_id: str) -> None:
    import uuid

    with api.factory() as s, s.begin():
        s.get(Application, uuid.UUID(app_id)).next_action_at = utcnow() - timedelta(seconds=1)


def test_disbursement_retry_uses_same_idempotency_key(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    api.sources.abs_failures = 1
    view = api.accept_and_sign(headers, app_id)
    assert view["status"] == "DISBURSEMENT_FAILED"
    _fire_timer(api, app_id)
    api.drain()
    assert api.get(headers, app_id)["status"] == "DISBURSED"
    assert api.sources.abs_keys == [app_id, app_id]


def test_offer_expires_by_timer(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    _fire_timer(api, app_id)
    api.drain()
    view = api.get(headers, app_id)
    assert view["status"] == "EXPIRED" and view["available_actions"] == []


# --- TS-07: негативные проверки ----------------------------------------------------------------


def test_ts07_submit_validation(api: Api) -> None:
    headers = api.login("client.green")
    draft = api.client.post(
        "/applications", json={"product_code": "EXPRESS", "amount_rub": 50_000_000}, headers=headers
    ).json()
    r = api.client.post(
        f"/applications/{draft['id']}/submit", json={"version": draft["version"]}, headers=headers
    )
    body = check_problem(r, 422, "VALIDATION_ERROR")
    codes = {(e["field"], e["code"]) for e in body["errors"]}
    assert ("amount_rub", "AMOUNT_ABOVE_MAX") in codes  # TS-07.3
    assert ("consents.bki", "CONSENT_MISSING") in codes  # TS-07.2
    assert ("term_months", "REQUIRED") in codes
    assert api.get(headers, draft["id"])["status"] == "DRAFT"


def test_ts07_pydantic_errors_are_problem_json(api: Api) -> None:
    headers = api.login("client.green")
    r = api.client.post("/applications", json={"amount_rub": -5, "unknown": 1}, headers=headers)
    body = check_problem(r, 422, "VALIDATION_ERROR")
    assert {e["field"] for e in body["errors"]} == {"amount_rub", "unknown"}


def test_ts07_bola_and_roles(api: Api) -> None:
    green, red = api.login("client.green"), api.login("client.red")
    app_id = api.client.post("/applications", json={}, headers=red).json()["id"]
    check_problem(api.client.get(f"/applications/{app_id}", headers=green), 404, "NOT_FOUND")  # TS-07.6
    check_problem(api.client.get(f"/applications/{app_id}/history", headers=green), 404, "NOT_FOUND")
    assert all(a["id"] != app_id for a in api.client.get("/applications", headers=green).json())
    # TS-07.5: клиент не может принимать решения банка.
    body = {"version": 1, "outcome": "APPROVED", "comment": "сам себе одобрил"}
    check_problem(
        api.client.post(f"/bank/applications/{app_id}/decision", json=body, headers=red), 403, "FORBIDDEN"
    )


def test_ts07_forbidden_transition_and_stale_version(api: Api) -> None:
    headers = api.login("client.green")
    draft = api.client.post("/applications", json={}, headers=headers).json()
    uw = api.login("underwriter")
    body = {"version": draft["version"], "outcome": "APPROVED", "comment": "DRAFT → APPROVED", "offers": []}
    check_problem(
        api.client.post(f"/bank/applications/{draft['id']}/decision", json=body, headers=uw),
        409,
        "TRANSITION_FORBIDDEN",
    )  # noqa: E501

    ok = api.client.patch(
        f"/applications/{draft['id']}",
        json={"version": draft["version"], "amount_rub": 1_000_000},
        headers=headers,
    )
    assert ok.json()["version"] == draft["version"] + 1
    stale = api.client.patch(
        f"/applications/{draft['id']}", json={"version": draft["version"], "amount_rub": 2}, headers=headers
    )
    check_problem(stale, 409, "VERSION_CONFLICT")  # TS-07.7


def test_ts07_idempotency(api: Api) -> None:
    headers = api.login("client.green")
    key = {"Idempotency-Key": "create-1"}
    first = api.client.post("/applications", json={"purpose": "Тест"}, headers={**headers, **key})
    again = api.client.post("/applications", json={"purpose": "Тест"}, headers={**headers, **key})
    assert again.status_code == 201 and again.json()["id"] == first.json()["id"]
    assert again.headers.get("Idempotent-Replay") == "true"
    assert len(api.client.get("/applications", headers=headers).json()) == 1  # TS-07.8
    other = api.client.post("/applications", json={"purpose": "Другое"}, headers={**headers, **key})
    check_problem(other, 422, "IDEMPOTENCY_KEY_REUSED")


def test_cancel_draft_and_submitted_cannot_be_cancelled(api: Api) -> None:
    headers = api.login("client.green")
    draft = api.client.post("/applications", json={}, headers=headers).json()
    r = api.client.post(
        f"/applications/{draft['id']}/cancel", json={"version": draft["version"]}, headers=headers
    )
    assert r.json()["status"] == "CANCELLED"

    submitted = api.submit_persona("green", headers)
    r = api.client.post(
        f"/applications/{submitted['id']}/cancel", json={"version": submitted["version"]}, headers=headers
    )
    check_problem(r, 409, "TRANSITION_FORBIDDEN")


def test_correlation_id_reaches_history(api: Api) -> None:
    headers = {**api.login("client.green"), "X-Correlation-Id": "demo-run-1"}
    app_id = api.client.post("/applications", json={}, headers=headers).json()["id"]
    assert api.history(headers, app_id)[0]["correlation_id"] == "demo-run-1"


def test_sse_streams_history(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    token = headers["Authorization"].split()[1]
    with api.client.stream("GET", f"/applications/{app_id}/events?access_token={token}") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        body = "".join(r.iter_text())
    assert "event: application.status_changed" in body
    assert '"to": "SUBMITTED"' in body


# --- Политика и роли в организации ---------------------------------------------------------


def test_policy_read_and_versioning(api: Api) -> None:
    uw, admin, client = api.login("underwriter"), api.login("admin"), api.login("client.green")
    v1 = check("Policy", api.client.get("/admin/policy", headers=uw).json())
    assert v1["version"] == "v1"
    assert v1["params"]["key_rate_pct"] == POLICY_V1["key_rate_pct"]  # значения — из risk/policy.py
    check_problem(api.client.get("/admin/policy", headers=client), 403, "FORBIDDEN")

    body = {"params": {"grade_premium_pp": {"C": 4.0}}, "comment": "Рейтинг C дороже"}
    check_problem(api.client.put("/admin/policy", json=body, headers=uw), 403, "FORBIDDEN")
    v2 = check("Policy", api.client.put("/admin/policy", json=body, headers=admin).json())
    assert v2["version"] == "v2" and v2["params"]["grade_premium_pp"]["C"] == 4.0
    # Глубокое слияние: остальные рейтинги и параметры — из активной версии.
    assert v2["params"]["grade_premium_pp"]["A"] == v1["params"]["grade_premium_pp"]["A"]
    assert v2["params"]["key_rate_pct"] == v1["params"]["key_rate_pct"]
    assert v2["created_by"]["name"] == "Администратор Демо"

    bad = api.client.put(
        "/admin/policy", json={"params": {"max_debt_load": 5}, "comment": "x"}, headers=admin
    )
    assert check_problem(bad, 422, "VALIDATION_ERROR")["errors"][0]["field"] == "params.max_debt_load"
    unknown = api.client.put("/admin/policy", json={"params": {"magic": 1}, "comment": "x"}, headers=admin)
    check_problem(unknown, 422, "VALIDATION_ERROR")
    assert api.client.get("/admin/policy", headers=uw).json()["version"] == "v2"


def test_policy_change_applies_without_release(api: Api) -> None:
    """Порог дозапроса опустили до 3% — «зелёную» (выручка на 3,2% выше оборотов) просят прислать выписку."""
    admin = api.login("admin")
    body = {"params": {"turnover_mismatch_info_request": 0.03}, "comment": "Строже сверяем выручку"}
    assert api.client.put("/admin/policy", json=body, headers=admin).status_code == 200

    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    assert api.get(headers, app_id)["status"] == "INFO_REQUESTED"
    dossier = api.client.get(f"/bank/applications/{app_id}", headers=api.login("underwriter")).json()
    assert dossier["decisions"][-1]["policy_version"] == "v2"


def test_policy_key_rate_moves_prices(api: Api) -> None:
    headers = api.login("client.green")
    before = {p["code"]: p["base_rate_pct"] for p in api.client.get("/products", headers=headers).json()}
    key_rate = POLICY_V1["key_rate_pct"] + 2.5
    api.client.put(
        "/admin/policy",
        json={"params": {"key_rate_pct": key_rate}, "comment": "ЦБ поднял ставку"},
        headers=api.login("admin"),
    )
    after = {p["code"]: p["base_rate_pct"] for p in api.client.get("/products", headers=headers).json()}
    assert all(round(after[c] - before[c], 2) == 2.5 for c in before)


def test_accountant_fills_owner_submits_and_signs(api: Api) -> None:
    accountant, owner = api.login("accountant.green"), api.login("client.green")
    me = check("Me", api.client.get("/me", headers=accountant).json())
    assert me["org_role"] == "ACCOUNTANT"

    a = PERSONAS["green"]["application"]
    form = {
        "product_code": a["product"],
        "amount_rub": a["amount"],
        "term_months": a["term_months"],
        "purpose": a["purpose"],
        "declared_monthly_revenue_rub": a["declared_monthly_revenue"],
        "current_loans_payment_rub": 150_000,
        "consents": {"bki": {"given": True}, "pd": {"given": True}},
    }
    draft = api.client.post("/applications", json=form, headers=accountant).json()
    assert "SUBMIT" not in draft["available_actions"] and "EDIT" in draft["available_actions"]
    r = api.client.post(
        f"/applications/{draft['id']}/submit", json={"version": draft["version"]}, headers=accountant
    )
    check_problem(r, 403, "FORBIDDEN")

    # Руководитель видит ту же заявку своей организации и подаёт её.
    view = api.get(owner, draft["id"])
    assert "SUBMIT" in view["available_actions"]
    r = api.client.post(
        f"/applications/{draft['id']}/submit", json={"version": view["version"]}, headers=owner
    )
    assert r.json()["status"] == "SUBMITTED"
    api.drain()

    seen_by_accountant = api.get(accountant, draft["id"])
    assert seen_by_accountant["status"] == "APPROVED"
    assert seen_by_accountant["available_actions"] == []
    offer = seen_by_accountant["decision"]["offers"][0]
    r = api.client.post(
        f"/applications/{draft['id']}/offers/{offer['id']}/accept",
        json={"version": seen_by_accountant["version"]},
        headers=accountant,
    )
    check_problem(r, 403, "FORBIDDEN")
    assert api.accept_and_sign(owner, draft["id"])["status"] == "DISBURSED"


# --- Вторая модель и LLM-объяснение ----------------------------------------------------------


def test_dossier_shows_challenger_model(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    dossier = check(
        "Dossier", api.client.get(f"/bank/applications/{app_id}", headers=api.login("underwriter")).json()
    )
    champion, challenger = dossier["score"], dossier["score"]["challenger"]
    assert challenger is not None and challenger["model_version"] != champion["model_version"]
    # Решение принимает чемпион: его версия — в скоринге досье.
    assert champion["model_version"] == "scorecard-v1"


def test_llm_explanation_after_commit(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    """LLM зовётся, когда решение уже закоммичено и видно клиенту, а не внутри транзакции."""
    from app.pipeline import run

    seen: list[str] = []

    def fake_explain(outcome, reasons, offers, **_):
        with api.factory() as s:
            seen.append(s.scalars(select(Application.status)).one())  # решение уже в БД
        return f"Решение: {outcome}. Вариантов: {len(list(offers))}."

    monkeypatch.setattr(settings, "llm_url", "http://ollama:11434")
    monkeypatch.setattr(run, "explain", fake_explain)
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()

    assert seen == ["APPROVED"]
    assert api.get(headers, app_id)["decision"]["explanation"] == "Решение: APPROVED. Вариантов: 1."


def test_llm_silent_keeps_template(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.pipeline import run

    monkeypatch.setattr(settings, "llm_url", "http://ollama:11434")
    monkeypatch.setattr(run, "explain", lambda *a, **k: None)
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    view = api.get(headers, app_id)
    assert view["status"] == "APPROVED" and view["decision"]["explanation"] is None


def test_routes_match_spec() -> None:
    """Каждый эндпоинт API описан в openapi.yaml, и каждый из спеки реализован."""

    def norm(path: str) -> str:
        return re.sub(r"\{[^}]+\}", "{}", path)

    def flat(routes):
        # FastAPI держит подключённые роутеры обёрткой с original_router.
        for route in routes:
            if hasattr(route, "original_router"):
                yield from flat(route.original_router.routes)
            else:
                yield route

    implemented = {
        (method.lower(), norm(route.path))
        for route in flat(app.routes)
        for method in getattr(route, "methods", None) or ()
        if method != "HEAD" and not route.path.startswith(("/docs", "/redoc", "/openapi"))
    }
    documented = {
        (method, norm(path))
        for path, item in SPEC["paths"].items()
        for method in item
        if method in ("get", "post", "put", "patch", "delete")
    }
    assert implemented - documented == set()
    assert documented - implemented == set()


def test_worker_marks_events_processed(api: Api) -> None:
    headers = api.login("client.green")
    api.submit_persona("green", headers)
    api.drain()
    with api.factory() as s:
        events = s.scalars(select(OutboxEvent)).all()
    assert events and all(e.processed_at is not None for e in events)


def test_metrics_business_slice_and_route_templates(api: Api) -> None:
    headers = api.login("client.green")
    app_id = api.submit_persona("green", headers)["id"]
    api.drain()
    api.get(headers, app_id)

    body = api.client.get("/metrics").text
    assert 'credit_applications{status="APPROVED"} 1.0' in body
    assert 'credit_decisions{decided_by="AUTO",outcome="APPROVED"} 1.0' in body
    assert "credit_outbox_pending 0.0" in body
    assert 'route="/applications/{app_id}"' in body  # шаблон роута, а не id заявки
    assert app_id not in body


def test_request_and_transitions_logged_with_one_correlation_id(
    api: Api, caplog: pytest.LogCaptureFixture
) -> None:
    headers = api.login("client.green")
    caplog.set_level(logging.INFO)
    draft = api.client.post(
        "/applications",
        json={"product_code": "EXPRESS", "amount_rub": 1_000_000, "term_months": 12},
        headers={**headers, "X-Correlation-Id": "trace-1"},
    )
    app_id = draft.json()["id"]
    api.client.get(f"/applications/{app_id}?access_token=secret", headers=headers)

    access = [r for r in caplog.records if r.name == "api.access"]
    created = next(r for r in access if r.route == "/applications" and r.method == "POST")
    assert created.status == 201 and created.path == "/applications"
    transition = next(r for r in caplog.records if r.name == "state_machine")
    assert transition.to == "DRAFT"
    assert all("secret" not in json.dumps(vars(r), default=str) for r in access)  # токен из query не пишем
