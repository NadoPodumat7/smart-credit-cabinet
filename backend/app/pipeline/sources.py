"""Клиент внешних источников (сервис mocks): ЕГРЮЛ/ЕГРИП, «Прозрачный бизнес», БКИ, ФССП, КАД,
ЕФРСБ, стоп-лист, обороты, анализ выписки и выдача в АБС.

Каждый запрос — с таймаутом; 5xx и таймауты повторяются с экспоненциальной задержкой
и джиттером, 4xx не повторяются. Источники опрашиваются параллельно.
Устойчивость дальше (circuit breaker, кэш) — зона Platform, сигнатуры не меняются.
"""

import asyncio
import random
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.config import settings

SOURCES = ("EGRUL", "PB", "BKI", "FSSP", "KAD", "EFRSB", "SANCTIONS", "TURNOVER")


@dataclass
class CheckResult:
    source: str
    status: str  # OK, ERROR
    attempts: int
    latency_ms: int
    data: dict[str, Any] | None = None
    error: str | None = None
    not_found: bool = False


class SourceError(Exception):
    def __init__(self, message: str, *, not_found: bool = False) -> None:
        super().__init__(message)
        self.not_found = not_found


class Sources(Protocol):
    async def fetch(self, source: str, inn: str, consent_id: str | None = None) -> CheckResult: ...

    async def analyze_statement(self, inn: str, document_id: str) -> dict[str, Any]: ...

    async def disburse(self, application_id: str, inn: str, amount_rub: int) -> dict[str, Any]: ...


async def fetch_all(
    sources: Sources, inn: str, consent_id: str | None, only: list[str] | None = None
) -> list[CheckResult]:
    names = only or list(SOURCES)
    return list(await asyncio.gather(*(sources.fetch(name, inn, consent_id) for name in names)))


class HttpSources:
    """Ходит в сервис mocks по HTTP."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        timeout: float | None = None,
        attempts: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        backoff_base: float = 0.2,
    ) -> None:
        self.base_url = base_url or settings.mocks_url
        self.timeout = timeout or settings.source_timeout_seconds
        self.attempts = attempts or settings.source_attempts
        self.transport = transport
        self.backoff_base = backoff_base

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, transport=self.transport)

    async def _request(self, method: str, path: str, **kwargs: Any) -> tuple[dict[str, Any], int]:
        """Запрос с ретраями. Возвращает (json, число попыток)."""
        last: Exception | None = None
        async with self._client() as client:
            for attempt in range(1, self.attempts + 1):
                try:
                    response = await client.request(method, path, **kwargs)
                    if response.status_code == 404:
                        raise SourceError("Не найдено в источнике", not_found=True)
                    if response.status_code >= 500:
                        raise httpx.HTTPStatusError(
                            f"HTTP {response.status_code}", request=response.request, response=response
                        )
                    response.raise_for_status()
                    return response.json(), attempt
                except SourceError:
                    raise
                except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                    last = exc
                    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500:
                        break
                    if attempt < self.attempts:
                        delay = self.backoff_base * 2 ** (attempt - 1)
                        await asyncio.sleep(delay + random.uniform(0, delay))
        raise SourceError(f"{type(last).__name__}: {last}") from last

    async def fetch(self, source: str, inn: str, consent_id: str | None = None) -> CheckResult:
        routes: dict[str, tuple[str, str, dict[str, Any]]] = {
            "EGRUL": ("GET", f"/egrul/{inn}", {}),
            "PB": ("GET", f"/pb/{inn}", {}),
            "BKI": ("POST", "/bki/report", {"json": {"inn": inn, "consent_id": consent_id}}),
            "FSSP": ("GET", f"/fssp/{inn}", {}),
            "KAD": ("GET", f"/kad/{inn}", {}),
            "EFRSB": ("GET", f"/efrsb/{inn}", {}),
            "SANCTIONS": ("POST", "/sanctions/check", {"json": {"inn": inn}}),
            "TURNOVER": ("GET", f"/bank/turnover/{inn}", {}),
        }
        method, path, kwargs = routes[source]
        started = time.monotonic()
        try:
            data, attempts = await self._request(method, path, **kwargs)
            return CheckResult(source, "OK", attempts, _ms(started), data=data)
        except SourceError as exc:
            return CheckResult(
                source, "ERROR", self.attempts, _ms(started), error=str(exc), not_found=exc.not_found
            )

    async def analyze_statement(self, inn: str, document_id: str) -> dict[str, Any]:
        data, _ = await self._request(
            "POST", "/statements/analyze", json={"inn": inn, "document_id": document_id}
        )
        return data

    async def disburse(self, application_id: str, inn: str, amount_rub: int) -> dict[str, Any]:
        data, _ = await self._request(
            "POST",
            "/abs/loans",
            json={"application_id": application_id, "inn": inn, "amount_rub": amount_rub},
            headers={"Idempotency-Key": application_id},
        )
        return data


def _ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


_default: Sources | None = None


def get_sources() -> Sources:
    """Зависимость FastAPI и воркера; тесты подменяют её фейком."""
    global _default
    if _default is None:
        _default = HttpSources()
    return _default
