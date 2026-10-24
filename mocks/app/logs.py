"""JSON-логи моков: строка на запрос с correlation_id из заголовка X-Correlation-Id —
тот же id, что у заявки в логах api и worker (make trace CID=<id>)."""

import json
import logging
import os
import re
import sys
from datetime import UTC, datetime

_STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime", "taskName"}

# ИНН, ОГРН, ОГРНИП в путях запросов (/companies/{inn}, /egrul/{inn}): у ИП это персональные данные
_IDS = re.compile(r"\d{10,15}")


def mask_ids(text: str) -> str:
    """7743158819 → 7743••••19: в логах видно, какой номер, но не весь."""
    return _IDS.sub(lambda m: m[0][:4] + "•" * (len(m[0]) - 6) + m[0][-2:], text)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "service": "mocks",
            "logger": record.name,
            "msg": record.getMessage(),
            **{k: v for k, v in vars(record).items() if k not in _STANDARD and not k.startswith("_")},
        }
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup() -> None:
    handler = logging.StreamHandler(sys.stdout)
    if os.getenv("LOG_FORMAT", "json") == "json":
        handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True  # строку на запрос пишет middleware
