"""Клиент внешних источников (сервис mocks): ЕГРЮЛ/ЕГРИП, «Прозрачный бизнес», БКИ, ФССП, КАД,
ЕФРСБ, стоп-лист, обороты, анализ выписки и выдача в АБС.

Каждый запрос — с таймаутом; 5xx и таймауты повторяются с экспоненциальной задержкой
и джиттером, 4xx не повторяются. Источники опрашиваются параллельно.
На каждый источник — circuit breaker: после SOURCE_BREAKER_FAILURES сбоев подряд запросы
не идут SOURCE_BREAKER_COOLDOWN_SECONDS, ответ — сразу ошибка, без ожидания таймаутов.
Справочные ответы (всё, кроме БКИ) кэшируются по ИНН на SOURCE_CACHE_TTL_SECONDS.
"""

import asyncio
import random
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app import metrics
from app.config import settings
from app.context import current_correlation_id
from app.pipeline.resilience import CLOSED, CircuitBreaker, TTLCache

SOURCES = ("EGRUL", "PB", "BKI", "FSSP", "KAD", "EFRSB", "SANCTIONS", "TURNOVER")
# БКИ не кэшируем: отчёт запрашивается по согласию конкретной заявки.
CACHEABLE = frozenset(SOURCES) - {"BKI"}


@dataclass
class CheckResult:
    source: str
    status: str  # OK, ERROR
    attempts: int
    latency_ms: int
    data: dict[str, Any] | None = None
    error: str | None = None
    not_found: bool = False
    circuit_breaker: str = CLOSED  # состояние breaker'а источника после запроса


class SourceError(Exception):
    def __init__(self, message: str, *, attempts: int, not_found: bool = False, outage: bool = False) -> None:
        super().__init__(message)
        self.attempts = attempts  # 0 — запрос не отправлялся: breaker открыт
        self.not_found = not_found
        self.outage = outage  # источник не ответил (5xx, таймаут, breaker), а не ответил отказом 4xx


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
        breaker: CircuitBreaker | None = None,
        cache: TTLCache | None = None,
    ) -> None:
        self.base_url = base_url or settings.mocks_url
        self.timeout = timeout or settings.source_timeout_seconds
        self.attempts = attempts or settings.source_attempts
        self.transport = transport
        self.backoff_base = backoff_base
        self.breaker = breaker or CircuitBreaker(
            settings.source_breaker_failures, settings.source_breaker_cooldown_seconds
        )
        self.cache = cache or TTLCache(settings.source_cache_ttl_seconds)

    def _client(self) -> httpx.AsyncClient:
        # correlation-id уходит и во внешний сервис: в логах mocks тот же id, что у заявки
        headers = {"X-Correlation-Id": cid} if (cid := current_correlation_id()) else {}
        return httpx.AsyncClient(
            base_url=self.base_url, timeout=self.timeout, transport=self.transport, headers=headers
        )

    async def _request(
        self, source: str, method: str, path: str, **kwargs: Any
    ) -> tuple[dict[str, Any], int]:
        """Запрос через breaker источника. Возвращает (json, число попыток)."""
        if not self.breaker.allow(source):
            self._observe(source, "short_circuit")
            raise SourceError(
                f"Circuit breaker открыт: {source} не отвечал, повтор через "
                f"{settings.source_breaker_cooldown_seconds:g} с",
                attempts=0,
                outage=True,
            )
        started = time.monotonic()
        try:
            result = await self._request_with_retries(method, path, **kwargs)
        except SourceError as exc:
            if exc.outage:
                self.breaker.failure(source)
            else:
                self.breaker.success(source)  # 4xx — источник жив, это ответ по существу
            outcome = "error" if exc.outage else "not_found" if exc.not_found else "rejected"
            self._observe(source, outcome, started)
            raise
        self.breaker.success(source)
        self._observe(source, "ok", started)
        return result

    def _observe(self, source: str, outcome: str, started: float | None = None) -> None:
        metrics.SOURCE_REQUESTS.labels(source, outcome).inc()
        if started is not None:
            metrics.SOURCE_SECONDS.labels(source).observe(time.monotonic() - started)
        metrics.BREAKER_STATE.labels(source).set(metrics.BREAKER_LEVEL[self.breaker.state(source)])

    async def _request_with_retries(
        self, method: str, path: str, **kwargs: Any
    ) -> tuple[dict[str, Any], int]:
        """Запрос с ретраями. Возвращает (json, число попыток)."""
        last: Exception | None = None
        async with self._client() as client:
            for attempt in range(1, self.attempts + 1):
                try:
                    response = await client.request(method, path, **kwargs)
                    if response.status_code == 404:
                        raise SourceError("Не найдено в источнике", attempts=attempt, not_found=True)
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
                        raise SourceError(f"HTTPStatusError: {exc}", attempts=attempt) from exc
                    if attempt < self.attempts:
                        delay = self.backoff_base * 2 ** (attempt - 1)
                        await asyncio.sleep(delay + random.uniform(0, delay))
        raise SourceError(f"{type(last).__name__}: {last}", attempts=self.attempts, outage=True) from last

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
        cached = self.cache.get((source, inn)) if source in CACHEABLE else None
        if cached is not None:  # из кэша: 0 попыток, 0 мс
            self._observe(source, "cache")
            return CheckResult(source, "OK", 0, 0, data=cached, circuit_breaker=self.breaker.state(source))
        started = time.monotonic()
        try:
            data, attempts = await self._request(source, method, path, **kwargs)
        except SourceError as exc:
            return CheckResult(
                source,
                "ERROR",
                exc.attempts,
                _ms(started),
                error=str(exc),
                not_found=exc.not_found,
                circuit_breaker=self.breaker.state(source),
            )
        if source in CACHEABLE:
            self.cache.put((source, inn), data)
        return CheckResult(
            source, "OK", attempts, _ms(started), data=data, circuit_breaker=self.breaker.state(source)
        )

    async def analyze_statement(self, inn: str, document_id: str) -> dict[str, Any]:
        data, _ = await self._request(
            "STATEMENTS", "POST", "/statements/analyze", json={"inn": inn, "document_id": document_id}
        )
        return data

    async def disburse(self, application_id: str, inn: str, amount_rub: int) -> dict[str, Any]:
        data, _ = await self._request(
            "ABS",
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
