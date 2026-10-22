"""Фейковые внешние источники на данных data/personas.yaml — без сети и задержек."""

import uuid
from typing import Any

from app import seed
from app.pipeline.sources import CheckResult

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


class FakeSources:
    def __init__(self) -> None:
        self.personas = {p["inn"]: p for p in seed.load_personas(seed.personas_path())}
        self.down: set[str] = set()  # источники «в хаосе»
        self.abs_failures = 0  # сколько раз АБС ответит ошибкой
        self.abs_keys: list[str] = []
        self.loans: dict[str, str] = {}

    async def fetch(self, source: str, inn: str, consent_id: str | None = None) -> CheckResult:
        if source in self.down:
            return CheckResult(source, "ERROR", 3, 5000, error="Таймаут 5 с, 3 попытки")
        persona = self.personas.get(inn)
        if persona is None:
            return CheckResult(source, "ERROR", 1, 10, error="Не найдено", not_found=True)
        if source == "BKI" and not consent_id:
            return CheckResult(source, "ERROR", 1, 10, error="Нет согласия")
        return CheckResult(source, "OK", 1, 10, data={"inn": inn, **persona[SOURCE_KEYS[source]]})

    async def analyze_statement(self, inn: str, document_id: str) -> dict[str, Any]:
        answer = (self.personas[inn].get("info_request") or {}).get("client_answer") or {}
        return {"additional_monthly_turnover": answer.get("additional_monthly_turnover", 0)}

    async def disburse(self, application_id: str, inn: str, amount_rub: int) -> dict[str, Any]:
        self.abs_keys.append(application_id)
        if self.abs_failures > 0:
            self.abs_failures -= 1
            raise RuntimeError("АБС недоступна")
        loan_id = self.loans.setdefault(application_id, str(uuid.uuid4()))
        return {"loan_id": loan_id, "status": "DISBURSED"}
