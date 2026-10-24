"""Моки внешних источников.

Ответы детерминированы по ИНН и берутся из data/personas.yaml.
Хаос-режим (MOCK_ERROR_RATE, /admin/chaos) роняет или замедляет любой источник — app/chaos.py.
"""

import asyncio
import logging
import os
import random
import time
import uuid
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app import chaos, logs, personas

LATENCY_MIN_MS = int(os.getenv("MOCK_LATENCY_MS_MIN", "200"))
LATENCY_MAX_MS = int(os.getenv("MOCK_LATENCY_MS_MAX", "1500"))

logs.setup()
access_log = logging.getLogger("mocks.access")

app = FastAPI(title="External mocks", version="0.1.0")


@app.middleware("http")
async def log_request(request: Request, call_next) -> Response:
    started = time.monotonic()
    response = await call_next(request)
    if request.url.path != "/health":  # healthcheck compose — каждые 5 с
        path = logs.mask_ids(request.url.path)
        access_log.info(
            "%s %s %s",
            request.method,
            path,
            response.status_code,
            extra={
                "correlation_id": request.headers.get("x-correlation-id"),
                "method": request.method,
                "path": path,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000),
            },
        )
    return response


async def _latency() -> None:
    if LATENCY_MAX_MS > 0:
        await asyncio.sleep(random.uniform(LATENCY_MIN_MS, LATENCY_MAX_MS) / 1000)


async def _source(inn: str, source: str) -> dict[str, Any]:
    await chaos.apply(source.upper())
    await _latency()
    persona = personas.get(inn)
    if persona is None:
        raise HTTPException(status_code=404, detail=f"ИНН {inn} не найден в источнике {source}")
    return {"inn": inn, **persona[source]}


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/egrul/{inn}", tags=["ЕГРЮЛ/ЕГРИП"])
async def egrul(inn: str) -> dict[str, Any]:
    return await _source(inn, "egrul")


@app.get("/pb/{inn}", tags=["Прозрачный бизнес"])
async def pb(inn: str) -> dict[str, Any]:
    return await _source(inn, "pb")


class BkiRequest(BaseModel):
    inn: str
    consent_id: str | None = None


@app.post("/bki/report", tags=["БКИ"])
async def bki_report(req: BkiRequest) -> dict[str, Any]:
    if not req.consent_id:
        raise HTTPException(status_code=403, detail="Нет согласия субъекта на запрос кредитной истории")
    return {"consent_id": req.consent_id, **await _source(req.inn, "bki")}


@app.get("/fssp/{inn}", tags=["ФССП"])
async def fssp(inn: str) -> dict[str, Any]:
    return await _source(inn, "fssp")


@app.get("/kad/{inn}", tags=["КАД"])
async def kad(inn: str) -> dict[str, Any]:
    return await _source(inn, "kad")


@app.get("/efrsb/{inn}", tags=["ЕФРСБ"])
async def efrsb(inn: str) -> dict[str, Any]:
    return await _source(inn, "efrsb")


class SanctionsRequest(BaseModel):
    inn: str


@app.post("/sanctions/check", tags=["Стоп-лист"])
async def sanctions(req: SanctionsRequest) -> dict[str, Any]:
    return await _source(req.inn, "sanctions")


@app.get("/bank/turnover/{inn}", tags=["Обороты по счёту"])
async def turnover(inn: str) -> dict[str, Any]:
    return await _source(inn, "turnover")


class DisbursementRequest(BaseModel):
    application_id: str
    inn: str
    amount_rub: int


# Выданные кредиты по заявке: повтор выдачи (ретрай после таймаута) не создаёт второй кредит.
_loans: dict[str, str] = {}


@app.post("/abs/loans", tags=["АБС"])
async def abs_loans(req: DisbursementRequest) -> dict[str, Any]:
    await chaos.apply("ABS")
    await _latency()
    loan_id = _loans.setdefault(req.application_id, str(uuid.uuid4()))
    return {"loan_id": loan_id, "status": "DISBURSED", **req.model_dump()}


class StatementRequest(BaseModel):
    inn: str
    document_id: str


@app.post("/statements/analyze", tags=["Анализ выписки"])
async def analyze_statement(req: StatementRequest) -> dict[str, Any]:
    """Разбор выписки из другого банка: сколько оборотов в месяц проходит мимо нашего счёта.

    Ответ — из personas.yaml → info_request.client_answer (сценарий «Дозапрос», TS-03).
    """
    await chaos.apply("STATEMENTS")
    await _latency()
    persona = personas.get(req.inn)
    if persona is None:
        raise HTTPException(status_code=404, detail=f"ИНН {req.inn} не найден")
    answer = (persona.get("info_request") or {}).get("client_answer") or {}
    return {
        "inn": req.inn,
        "document_id": req.document_id,
        "additional_monthly_turnover": answer.get("additional_monthly_turnover", 0),
    }


class ChaosRequest(BaseModel):
    source: Literal[chaos.SOURCES + ("ALL",)]  # type: ignore[valid-type]
    error_rate: float = Field(default=1.0, ge=0, le=1, description="Доля ответов 503: 1 — источник лежит")
    latency_ms: int = Field(default=0, ge=0, le=60_000, description="Добавочная задержка ответа, мс")


@app.get("/admin/chaos", tags=["Хаос-режим"])
def chaos_state() -> dict[str, dict]:
    """Текущие сбои по источникам и сколько ошибок уже отдано."""
    return chaos.snapshot()


@app.post("/admin/chaos", tags=["Хаос-режим"])
def chaos_set(req: ChaosRequest) -> dict[str, dict]:
    """Уронить или замедлить источник: `{"source": "BKI"}` — БКИ отвечает 503,
    `{"source": "EGRUL", "error_rate": 0, "latency_ms": 8000}` — ЕГРЮЛ отвечает дольше таймаута."""
    chaos.configure(req.source, error_rate=req.error_rate, latency_ms=req.latency_ms)
    return chaos.snapshot()


@app.delete("/admin/chaos", tags=["Хаос-режим"])
def chaos_reset() -> dict[str, dict]:
    """Все источники снова здоровы (доля ошибок — из MOCK_ERROR_RATE)."""
    chaos.reset()
    return chaos.snapshot()
