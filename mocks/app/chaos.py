"""Хаос-режим: управляемые сбои источников для демо отказоустойчивости конвейера.

По каждому источнику — доля ответов 503 (`error_rate`) и добавочная задержка (`latency_ms`).
Задержка больше таймаута источника в бэкенде (SOURCE_TIMEOUT_SECONDS, 5 с) — это таймаут.
MOCK_ERROR_RATE задаёт долю ошибок всех источников при старте и после сброса.
Состояние живёт в памяти процесса: моки запускаются одним процессом uvicorn.
"""

import asyncio
import logging
import os
import random
from dataclasses import asdict, dataclass

from fastapi import HTTPException

# Коды совпадают с backend/app/pipeline/sources.py: SOURCES + выдача в АБС и анализ выписки.
SOURCES = ("EGRUL", "PB", "BKI", "FSSP", "KAD", "EFRSB", "SANCTIONS", "TURNOVER", "ABS", "STATEMENTS")

log = logging.getLogger("chaos")


@dataclass
class SourceChaos:
    error_rate: float = 0.0
    latency_ms: int = 0
    injected_errors: int = 0


def _default_error_rate() -> float:
    return min(max(float(os.getenv("MOCK_ERROR_RATE", "0")), 0.0), 1.0)


_state: dict[str, SourceChaos] = {}


def reset() -> None:
    rate = _default_error_rate()
    _state.clear()
    _state.update({s: SourceChaos(error_rate=rate) for s in SOURCES})


def configure(source: str, *, error_rate: float, latency_ms: int) -> None:
    for name in SOURCES if source == "ALL" else (source,):
        _state[name] = SourceChaos(error_rate=error_rate, latency_ms=latency_ms)
        log.warning("chaos %s: error_rate=%.2f latency_ms=%d", name, error_rate, latency_ms)


def snapshot() -> dict[str, dict]:
    return {name: asdict(c) for name, c in _state.items()}


async def apply(source: str) -> None:
    """Вызывается в начале обработки запроса к источнику: задержка и/или 503."""
    c = _state[source]
    if c.latency_ms:
        await asyncio.sleep(c.latency_ms / 1000)
    if c.error_rate and random.random() < c.error_rate:
        c.injected_errors += 1
        log.warning("chaos: %s отвечает 503", source, extra={"source": source})
        raise HTTPException(status_code=503, detail=f"Хаос-режим: источник {source} недоступен")


reset()
