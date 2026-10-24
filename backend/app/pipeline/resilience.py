"""Circuit breaker и кэш ответов внешних источников.

Состояние — в памяти процесса: у каждой реплики api и worker свой breaker и свой кэш.
Это нормально для breaker'а (каждый процесс сам перестаёт ходить в лежащий источник) и для кэша
справочных данных; общий кэш между репликами — Redis, когда он появится.
Без asyncio-примитивов: воркер вызывает конвейер через asyncio.run(), то есть каждый раз в новом цикле.
"""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

CLOSED, OPEN, HALF_OPEN = "CLOSED", "OPEN", "HALF_OPEN"


@dataclass
class _State:
    failures: int = 0
    opened_at: float | None = None
    trial_at: float | None = None  # когда пропустили пробный запрос в HALF_OPEN


class CircuitBreaker:
    """CLOSED → после `failures` сбоев подряд OPEN: запросы не идут, сразу ошибка.
    Через `cooldown` секунд — HALF_OPEN: один пробный запрос; успех → CLOSED, сбой → снова OPEN.
    """

    def __init__(self, failures: int, cooldown: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.threshold = failures
        self.cooldown = cooldown
        self.clock = clock
        self._states: dict[str, _State] = {}
        self._lock = threading.Lock()

    def _get(self, name: str) -> _State:
        return self._states.setdefault(name, _State())

    def state(self, name: str) -> str:
        with self._lock:
            s = self._get(name)
            if s.opened_at is None:
                return CLOSED
            return HALF_OPEN if self.clock() - s.opened_at >= self.cooldown else OPEN

    def allow(self, name: str) -> bool:
        """Можно ли идти в источник. В HALF_OPEN пропускает один пробный запрос за cooldown."""
        with self._lock:
            s = self._get(name)
            if s.opened_at is None:
                return True
            now = self.clock()
            if now - s.opened_at < self.cooldown:
                return False
            if s.trial_at is not None and now - s.trial_at < self.cooldown:
                return False  # пробный запрос уже в пути
            s.trial_at = now
            return True

    def success(self, name: str) -> None:
        with self._lock:
            self._states[name] = _State()

    def failure(self, name: str) -> None:
        with self._lock:
            s = self._get(name)
            s.failures += 1
            if s.opened_at is not None or s.failures >= self.threshold:
                s.opened_at, s.trial_at = self.clock(), None

    def snapshot(self) -> dict[str, str]:
        return {name: self.state(name) for name in list(self._states)}


class TTLCache:
    """Ответы источников по ключу (источник, ИНН) на `ttl` секунд; ttl = 0 — кэш выключен."""

    def __init__(self, ttl: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl = ttl
        self.clock = clock
        self._items: dict[tuple[str, str], tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: tuple[str, str]) -> Any | None:
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            if self.clock() >= item[0]:
                del self._items[key]
                return None
            return item[1]

    def put(self, key: tuple[str, str], value: Any) -> None:
        if self.ttl > 0:
            with self._lock:
                self._items[key] = (self.clock() + self.ttl, value)
