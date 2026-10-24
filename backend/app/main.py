import logging
import re
import time
import uuid
from functools import cache
from pathlib import Path
from typing import Any

import yaml
from fastapi import Depends, FastAPI, Request, Response, status
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app import db, errors, logs, metrics
from app.api import admin, applications, bank, catalog, events
from app.context import set_correlation_id

OPENAPI_PATH = Path(__file__).resolve().parents[1] / "openapi.yaml"
CORRELATION_HEADER = "X-Correlation-Id"
_CORRELATION_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")

logs.setup("api")
access_log = logging.getLogger("api.access")
# Healthcheck'и compose и опрос Prometheus — каждые 5 с, в логе они только шум
QUIET_ROUTES = frozenset({"/health", "/health/ready", "/metrics"})

app = FastAPI(title="Credit API", version="0.1.0")
errors.install(app)
app.include_router(catalog.router)
app.include_router(applications.router)
app.include_router(events.router)
app.include_router(bank.router)
app.include_router(admin.router)


@app.middleware("http")
async def correlation_id(request: Request, call_next) -> Response:
    """X-Correlation-Id из запроса (фронт шлёт его всегда) или новый; он попадает в историю,
    аудит, outbox и логи и возвращается в ответе."""
    value = request.headers.get(CORRELATION_HEADER, "")
    value = value if _CORRELATION_RE.match(value) else uuid.uuid4().hex
    set_correlation_id(value)
    started = time.monotonic()
    try:
        response = await call_next(request)
        # Шаблон роута, а не путь: /applications/{app_id}, иначе метка на каждую заявку
        route = getattr(request.scope.get("route"), "path", "unmatched")
        if route not in QUIET_ROUTES:
            seconds = time.monotonic() - started
            metrics.HTTP_REQUESTS.labels(request.method, route, response.status_code).inc()
            metrics.HTTP_SECONDS.labels(request.method, route).observe(seconds)
            # Путь без query (в ?access_token= у SSE лежит токен), ИНН в пути замаскирован
            path = logs.mask_ids(request.url.path)
            access_log.info(
                "%s %s %s",
                request.method,
                path,
                response.status_code,
                extra={
                    "method": request.method,
                    "route": route,
                    "path": path,
                    "status": response.status_code,
                    "duration_ms": round(seconds * 1000),
                },
            )
    finally:
        set_correlation_id(None)
    response.headers[CORRELATION_HEADER] = value
    return response


@cache
def _contract() -> dict[str, Any]:
    return yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))


def custom_openapi() -> dict[str, Any]:
    """Swagger /docs показывает контракт backend/openapi.yaml, а не автосгенерированную схему."""
    return _contract()


app.openapi = custom_openapi


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    """Liveness: процесс жив."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["service"])
def ready(response: Response) -> dict[str, str]:
    """Readiness: есть соединение с БД."""
    if not db.ping():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "db": "down"}
    return {"status": "ok", "db": "up"}


@app.get("/metrics", tags=["service"])
def prometheus_metrics(session_factory=Depends(db.get_session_factory)) -> Response:
    """Метрики Prometheus: HTTP-запросы и бизнес-срез из БД (app/metrics.py)."""
    with session_factory() as session:
        metrics.refresh_from_db(session)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
