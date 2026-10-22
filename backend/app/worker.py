"""Воркер конвейера.

Сейчас только heartbeat. В пятницу здесь появится разбор outbox через
SELECT ... FOR UPDATE SKIP LOCKED и таймеры дозапроса и оферты.
"""

import logging
import sys
import tempfile
import time
from pathlib import Path

from app.config import settings

HEARTBEAT_FILE = Path(tempfile.gettempdir()) / "worker-heartbeat"
HEARTBEAT_MAX_AGE_SECONDS = 30

log = logging.getLogger("worker")


def run() -> None:
    logging.basicConfig(level=settings.log_level)
    log.info("worker started, poll interval %.1fs", settings.worker_poll_interval)
    while True:
        HEARTBEAT_FILE.touch()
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
