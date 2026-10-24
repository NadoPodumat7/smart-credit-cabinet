import asyncio

import httpx
import pytest

from app.pipeline.resilience import CircuitBreaker, TTLCache
from app.pipeline.sources import SOURCES, HttpSources, SourceError, fetch_all


def sources(handler) -> HttpSources:
    return HttpSources("http://mocks", attempts=3, backoff_base=0, transport=httpx.MockTransport(handler))


def test_retries_5xx_then_ok() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(503) if len(calls) < 3 else httpx.Response(200, json={"status": "ACTIVE"})

    result = asyncio.run(sources(handler).fetch("EGRUL", "7743158819"))
    assert (result.status, result.attempts, result.data) == ("OK", 3, {"status": "ACTIVE"})


def test_404_is_not_retried() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    result = asyncio.run(sources(handler).fetch("EGRUL", "9909000011"))
    assert result.status == "ERROR" and result.not_found and len(calls) == 1


def test_timeouts_exhaust_attempts() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    result = asyncio.run(sources(handler).fetch("BKI", "7743158819", "consent-1"))
    assert result.status == "ERROR" and not result.not_found and "ReadTimeout" in result.error


def test_fetch_all_parallel_and_bki_gets_consent() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen[request.url.path] = request.content
        return httpx.Response(200, json={})

    results = asyncio.run(fetch_all(sources(handler), "7743158819", "consent-1"))
    assert {r.source for r in results} == set(SOURCES)
    assert b"consent-1" in seen["/bki/report"]


def test_disburse_sends_idempotency_key() -> None:
    headers = {}

    def handler(request: httpx.Request) -> httpx.Response:
        headers.update(request.headers)
        return httpx.Response(200, json={"loan_id": "L-1"})

    asyncio.run(sources(handler).disburse("app-42", "7743158819", 1_000_000))
    assert headers["idempotency-key"] == "app-42"


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def guarded(handler, clock: Clock, ttl: float = 0) -> HttpSources:
    return HttpSources(
        "http://mocks",
        attempts=2,
        backoff_base=0,
        transport=httpx.MockTransport(handler),
        breaker=CircuitBreaker(failures=3, cooldown=30, clock=clock),
        cache=TTLCache(ttl, clock=clock),
    )


def test_breaker_opens_after_failures_and_stops_calls() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    src = guarded(handler, Clock())
    for _ in range(3):
        result = asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    assert result.circuit_breaker == "OPEN" and len(calls) == 6  # 3 сбоя × 2 попытки

    result = asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    assert (result.status, result.attempts, result.circuit_breaker) == ("ERROR", 0, "OPEN")
    assert "Circuit breaker" in result.error and len(calls) == 6  # в источник не ходили
    assert asyncio.run(src.fetch("EGRUL", "7743158819")).circuit_breaker == "CLOSED"  # у каждого свой


def test_breaker_half_open_trial_closes_or_reopens() -> None:
    clock, healthy = Clock(), {"ok": False}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={}) if healthy["ok"] else httpx.Response(503)

    src = guarded(handler, clock)
    for _ in range(3):
        asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    clock.now = 30
    assert src.breaker.state("BKI") == "HALF_OPEN"
    assert asyncio.run(src.fetch("BKI", "7743158819", "c-1")).circuit_breaker == "OPEN"  # проба не прошла

    clock.now = 60
    healthy["ok"] = True
    result = asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    assert (result.status, result.circuit_breaker) == ("OK", "CLOSED")


def test_4xx_does_not_trip_breaker() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    src = guarded(handler, Clock())
    for _ in range(5):
        result = asyncio.run(src.fetch("BKI", "7743158819"))
    assert (result.status, result.attempts, result.circuit_breaker) == ("ERROR", 1, "CLOSED")


def test_open_breaker_fails_disbursement_fast() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    src = guarded(handler, Clock())
    for _ in range(3):
        with pytest.raises(SourceError):
            asyncio.run(src.disburse("app-1", "7743158819", 1_000_000))
    with pytest.raises(SourceError) as exc:
        asyncio.run(src.disburse("app-1", "7743158819", 1_000_000))
    assert exc.value.attempts == 0 and exc.value.outage


def test_cache_reference_sources_but_not_bki() -> None:
    clock, calls = Clock(), []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(200, json={"status": "ACTIVE"})

    src = guarded(handler, clock, ttl=300)
    first = asyncio.run(src.fetch("EGRUL", "7743158819"))
    again = asyncio.run(src.fetch("EGRUL", "7743158819"))
    assert first.attempts == 1 and (again.attempts, again.data) == (0, {"status": "ACTIVE"})
    asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    asyncio.run(src.fetch("BKI", "7743158819", "c-1"))
    assert calls.count("/egrul/7743158819") == 1 and calls.count("/bki/report") == 2

    clock.now = 301  # TTL истёк
    asyncio.run(src.fetch("EGRUL", "7743158819"))
    assert calls.count("/egrul/7743158819") == 2


def test_errors_are_not_cached() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    src = guarded(handler, Clock(), ttl=300)
    asyncio.run(src.fetch("EGRUL", "9909000011"))
    asyncio.run(src.fetch("EGRUL", "9909000011"))
    assert len(calls) == 2
