"""Воркер конвейера.

Цикл: события outbox (SELECT … FOR UPDATE SKIP LOCKED — несколько воркеров не берут одно
событие) → run_pipeline(); затем таймеры applications.next_action_at → run_timer().
Доставка at-least-once, шаги конвейера идемпотентны. Масштабирование: docker compose up --scale worker=2.
"""

import logging
import sys
import tempfile
import time
import uuid
from datetime import timedelta
from pathlib import Path

from prometheus_client import start_http_server
from sqlalchemy import select

from app.config import settings
from app.context import set_correlation_id
from app.db import SessionLocal
from app.models import Application, OutboxEvent, utcnow
from app.pipeline.run import AUTOMATIC, SessionFactory, run_pipeline, run_timer
from app.pipeline.sources import Sources, get_sources
from app.state_machine import EVENT_STATUS_CHANGED

HEARTBEAT_FILE = Path(tempfile.gettempdir()) / "worker-heartbeat"
HEARTBEAT_MAX_AGE_SECONDS = 30
BATCH = 20
LEASE_SECONDS = 120
MAX_BACKOFF_SECONDS = 300

log = logging.getLogger("worker")


def claim(session_factory: SessionFactory) -> list[tuple[int, str, str, dict, str]]:
    """Берёт пачку событий в аренду: SKIP LOCKED + сдвиг available_at на LEASE.

    Блокировку не держим во время обработки: конвейер пишет в своих транзакциях.
    Если воркер упадёт, событие вернётся в очередь по истечении аренды (at-least-once).
    """
    with session_factory() as session:
        events = session.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.processed_at.is_(None), OutboxEvent.available_at <= utcnow())
            .order_by(OutboxEvent.id)
            .limit(BATCH)
            .with_for_update(skip_locked=True)
        ).all()
        lease_until = utcnow() + timedelta(seconds=LEASE_SECONDS)
        claimed = []
        for e in events:
            e.available_at = lease_until
            claimed.append((e.id, e.event_type, e.aggregate_id, e.payload, e.correlation_id))
        session.commit()
        return claimed


def process_outbox(session_factory: SessionFactory, sources: Sources) -> int:
    """Обрабатывает пачку событий. Возвращает их число."""
    claimed = claim(session_factory)
    for event_id, event_type, aggregate_id, payload, correlation_id in claimed:
        set_correlation_id(correlation_id)
        error = None
        try:
            if event_type == EVENT_STATUS_CHANGED and payload.get("to") in AUTOMATIC:
                run_pipeline(session_factory, uuid.UUID(aggregate_id), sources)
        except Exception as exc:
            log.exception("event %s failed", event_id)
            error = f"{type(exc).__name__}: {exc}"[:2000]
        finally:
            set_correlation_id(None)
        with session_factory() as session:
            event = session.get(OutboxEvent, event_id)
            if error is None:
                event.processed_at = utcnow()
            else:
                event.attempts += 1
                event.last_error = error
                event.available_at = utcnow() + timedelta(seconds=min(2**event.attempts, MAX_BACKOFF_SECONDS))
            session.commit()
    return len(claimed)


def process_timers(session_factory: SessionFactory, sources: Sources) -> int:
    with session_factory() as session:
        due = session.scalars(
            select(Application.id)
            .where(Application.next_action_at.is_not(None), Application.next_action_at <= utcnow())
            .order_by(Application.next_action_at)
            .limit(BATCH)
        ).all()
    for app_id in due:
        try:
            run_timer(session_factory, app_id, sources)
        except Exception:
            log.exception("timer for %s failed", app_id)
    return len(due)


def run_once(session_factory: SessionFactory = SessionLocal, sources: Sources | None = None) -> int:
    sources = sources or get_sources()
    return process_outbox(session_factory, sources) + process_timers(session_factory, sources)


def run() -> None:
    logging.basicConfig(level=settings.log_level)
    start_http_server(settings.metrics_port)
    log.info(
        "worker started, poll interval %.1fs, metrics :%d",
        settings.worker_poll_interval,
        settings.metrics_port,
    )
    while True:
        HEARTBEAT_FILE.touch()
        try:
            busy = run_once()
        except Exception:
            log.exception("worker iteration failed")
            busy = 0
        if not busy:
            time.sleep(settings.worker_poll_interval)


def healthcheck() -> int:
    if not HEARTBEAT_FILE.exists():
        return 1
    age = time.time() - HEARTBEAT_FILE.stat().st_mtime
    return 0 if age < HEARTBEAT_MAX_AGE_SECONDS else 1


if __name__ == "__main__":
    if "--healthcheck" in sys.argv:
        sys.exit(healthcheck())
    run()
