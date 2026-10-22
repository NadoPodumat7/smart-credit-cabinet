import asyncio

import httpx

from app.pipeline.sources import SOURCES, HttpSources, fetch_all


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
