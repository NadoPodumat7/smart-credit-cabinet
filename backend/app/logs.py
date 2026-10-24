"""Логи api, worker и migrate: одна строка — один JSON с correlation_id.

По correlation_id запрос клиента прослеживается через api → outbox → worker → mocks:
`make trace CID=<id>`. Поля из `extra=` попадают в JSON как есть. LOG_FORMAT=text — обычный текст
для локальной разработки.
"""

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

from app.config import settings
from app.context import current_correlation_id

# Атрибуты LogRecord, которые не нужно дублировать в JSON
_STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime", "taskName"}

# ИНН, ОГРН, ОГРНИП в путях запросов (/companies/{inn}, /egrul/{inn}): у ИП это персональные данные
_IDS = re.compile(r"\d{10,15}")


def mask_ids(text: str) -> str:
    """7743158819 → 7743••••19: в логах видно, какой номер, но не весь."""
    return _IDS.sub(lambda m: m[0][:4] + "•" * (len(m[0]) - 6) + m[0][-2:], text)


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str) -> None:
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "service": self.service,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        correlation_id = current_correlation_id()
        if correlation_id:
            entry["correlation_id"] = correlation_id
        entry.update({k: v for k, v in vars(record).items() if k not in _STANDARD and not k.startswith("_")})
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup(service: str) -> None:
    """Логи процесса в stdout. Вызывается один раз при старте api, worker и сида."""
    handler = logging.StreamHandler(sys.stdout)
    if settings.log_format == "json":
        handler.setFormatter(JsonFormatter(service))
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers = [h for h in root.handlers if not getattr(h, "_app_handler", False)]
    handler._app_handler = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(settings.log_level)
    # Логи uvicorn — тем же форматом; строку на запрос пишет middleware api (с роутом и correlation_id)
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True
    # httpx пишет полный адрес с ИНН; обращения к источникам видны в логах mocks и в метриках
    logging.getLogger("httpx").setLevel(logging.WARNING)
