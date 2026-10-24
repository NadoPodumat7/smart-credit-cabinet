import json
import logging

from app.context import set_correlation_id
from app.logs import JsonFormatter


def test_json_line_has_correlation_id_and_extra() -> None:
    record = logging.LogRecord("pipeline", logging.INFO, __file__, 1, "шаг %s", ("ENRICHING",), None)
    record.application = "CR-2026-000001"
    set_correlation_id("cid-42")
    try:
        line = json.loads(JsonFormatter("worker").format(record))
    finally:
        set_correlation_id(None)
    assert line["service"] == "worker" and line["msg"] == "шаг ENRICHING"
    assert line["correlation_id"] == "cid-42" and line["application"] == "CR-2026-000001"


def test_inn_masked_in_paths() -> None:
    from app.logs import mask_ids

    assert mask_ids("/companies/7743158819") == "/companies/7743••••19"
    assert mask_ids("/egrul/771579730908") == "/egrul/7715••••••08"  # ИНН ИП — персональные данные
    assert mask_ids("/applications/42") == "/applications/42"
