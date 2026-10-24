"""Контекст запроса: correlation-id.

Middleware API кладёт сюда X-Correlation-Id из заголовка (фронт шлёт его в каждом запросе),
воркер — correlation_id из события outbox. Им помечаются StatusHistory, аудит и логи.
"""

import uuid
from contextvars import ContextVar

_correlation_id: ContextVar[str | None] = ContextVar("correlation_id", default=None)


def get_correlation_id() -> str:
    """Текущий correlation-id; если его нет (скрипт, тест) — новый."""
    return _correlation_id.get() or uuid.uuid4().hex


def current_correlation_id() -> str | None:
    """Текущий correlation-id без генерации нового — для логов."""
    return _correlation_id.get()


def set_correlation_id(value: str | None) -> None:
    _correlation_id.set(value)
