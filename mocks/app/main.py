"""Моки внешних источников.

Ответы детерминированы по ИНН и берутся из data/personas.yaml.
Хаос-режим (MOCK_ERROR_RATE, POST /admin/chaos) появится в субботу.
"""

import asyncio
import os
import random
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app import personas

LATENCY_MIN_MS = int(os.getenv("MOCK_LATENCY_MS_MIN", "200"))
LATENCY_MAX_MS = int(os.getenv("MOCK_LATENCY_MS_MAX", "1500"))

app = FastAPI(title="External mocks", version="0.1.0")


async def _latency() -> None:
    if LATENCY_MAX_MS > 0:
        await asyncio.sleep(random.uniform(LATENCY_MIN_MS, LATENCY_MAX_MS) / 1000)


async def _source(inn: str, source: str) -> dict[str, Any]:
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


@app.post("/abs/loans", tags=["АБС"])
async def abs_loans(req: DisbursementRequest) -> dict[str, Any]:
    await _latency()
    return {"loan_id": str(uuid.uuid4()), "status": "DISBURSED", **req.model_dump()}
