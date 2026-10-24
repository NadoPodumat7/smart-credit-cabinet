"""Метрики Prometheus.

api отдаёт GET /metrics: HTTP-запросы и бизнес-срез из БД на момент опроса (заявки по статусам, решения,
очередь outbox) — одинаковый при любом числе воркеров. worker отдаёт свои метрики на :METRICS_PORT
(источники, circuit breaker, шаги конвейера); Prometheus находит все реплики worker через DNS Docker.
Дашборд Grafana — deploy/observability/.
"""

from prometheus_client import Counter, Gauge, Histogram
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Application, Decision, OutboxEvent, as_utc, utcnow

HTTP_REQUESTS = Counter("credit_http_requests_total", "Запросы к API", ["method", "route", "status"])
HTTP_SECONDS = Histogram("credit_http_request_seconds", "Время ответа API", ["method", "route"])

SOURCE_REQUESTS = Counter(
    "credit_source_requests_total",
    "Обращения к внешним источникам: ok, not_found, rejected (4xx), error (5xx/таймаут), "
    "short_circuit (breaker открыт, запрос не отправлялся), cache (ответ из кэша)",
    ["source", "outcome"],
)
SOURCE_SECONDS = Histogram(
    "credit_source_request_seconds",
    "Время запроса к источнику с учётом ретраев",
    ["source"],
    buckets=(0.1, 0.25, 0.5, 1, 1.5, 2, 3, 5, 10, 20),
)
BREAKER_STATE = Gauge(
    "credit_source_circuit_breaker_state",
    "Circuit breaker источника: 0 CLOSED, 1 HALF_OPEN, 2 OPEN",
    ["source"],
)
BREAKER_LEVEL = {"CLOSED": 0, "HALF_OPEN": 1, "OPEN": 2}

PIPELINE_STEP_SECONDS = Histogram(
    "credit_pipeline_step_seconds",
    "Время автоматического шага конвейера по статусу, из которого он двигает заявку",
    ["step"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20),
)

APPLICATIONS = Gauge("credit_applications", "Заявки по текущему статусу", ["status"])
DECISIONS = Gauge("credit_decisions", "Принятые решения", ["outcome", "decided_by"])
OUTBOX_PENDING = Gauge("credit_outbox_pending", "Необработанные события outbox")
OUTBOX_OLDEST_SECONDS = Gauge(
    "credit_outbox_oldest_pending_seconds", "Возраст старейшего необработанного события"
)


def refresh_from_db(session: Session) -> None:
    """Бизнес-срез для GET /metrics: считается запросом к БД при каждом опросе Prometheus."""
    APPLICATIONS.clear()
    for status, count in session.execute(
        select(Application.status, func.count()).group_by(Application.status)
    ):
        APPLICATIONS.labels(status).set(count)

    DECISIONS.clear()
    rows = session.execute(
        select(Decision.outcome, Decision.decided_by, func.count())
        .where(Decision.is_recommendation.is_(False))
        .group_by(Decision.outcome, Decision.decided_by)
    )
    for outcome, decided_by, count in rows:
        DECISIONS.labels(outcome, decided_by).set(count)

    pending, oldest = session.execute(
        select(func.count(), func.min(OutboxEvent.created_at)).where(OutboxEvent.processed_at.is_(None))
    ).one()
    OUTBOX_PENDING.set(pending)
    OUTBOX_OLDEST_SECONDS.set(max((utcnow() - as_utc(oldest)).total_seconds(), 0) if oldest else 0)
