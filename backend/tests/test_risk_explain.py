"""Объяснение решения: LLM пересказывает, а при любой проблеме возвращаем None (фронт берёт шаблон)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest

from risk.explain import explain, facts, prompt, template

OFFERS = [
    SimpleNamespace(kind="SMALLER_AMOUNT", amount_rub=1_600_000, term_months=24, rate_pct=23.5),
    SimpleNamespace(kind="UMBRELLA_MSP", amount_rub=2_500_000, term_months=36, rate_pct=23.5),
]
REASONS = ["HIGH_DEBT_LOAD", "BKI_DELINQUENCY_LT30"]


class FakeOllama(BaseHTTPRequestHandler):
    answer = ""
    received: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802 — имя метода задаёт http.server
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.received.append(body)
        payload = json.dumps({"response": FakeOllama.answer}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args) -> None:
        pass


@pytest.fixture
def ollama():
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    FakeOllama.received = []
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def run(url: str | None) -> str | None:
    return explain("COUNTER_OFFER", REASONS, OFFERS, llm_url=url, model="test-model", timeout=2)


def test_llm_text_is_returned(ollama: str) -> None:
    FakeOllama.answer = (
        "Мы можем выдать 1,6 млн ₽ на 24 месяца под 23,5%. Платежи сейчас заняли бы много выручки."
    )

    assert run(ollama) == FakeOllama.answer
    assert FakeOllama.received[0]["model"] == "test-model"


def test_made_up_numbers_are_rejected(ollama: str) -> None:
    FakeOllama.answer = "Мы одобрим 5 млн ₽ под 12%."

    assert run(ollama) is None


def test_empty_answer_is_rejected(ollama: str) -> None:
    FakeOllama.answer = "   "

    assert run(ollama) is None


def test_llm_off_or_unreachable_gives_none() -> None:
    assert run(None) is None
    assert run("http://127.0.0.1:9") is None


def test_prompt_has_no_personal_data() -> None:
    text = prompt(facts("COUNTER_OFFER", REASONS, OFFERS))

    # Только исход, причины и условия: в facts нет полей для названия, ИНН и имён.
    assert set(facts("COUNTER_OFFER", REASONS, OFFERS)) == {"решение", "суть", "причины", "варианты"}
    assert "ИНН" not in text and "ООО" not in text


def test_template_uses_texts_from_ru_json() -> None:
    text = template("COUNTER_OFFER", REASONS, OFFERS)

    assert "Платежи по кредитам заняли бы большую часть выручки." in text
    assert "1 600 000 ₽" in text
    assert "{" not in text
