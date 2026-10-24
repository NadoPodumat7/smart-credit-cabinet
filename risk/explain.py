"""Объяснение решения простым языком. Владелец — Risk & AI.

Решение уже принято правилами и scorecard, LLM его только пересказывает. На вход модели идут
исход, коды причин с текстами из copy/ru.json и условия кредита. Названия компании, ИНН и имён
там нет. Если LLM выключена, не ответила за таймаут или в ответе есть цифры, которых нет
в условиях, explain() возвращает None, и фронт собирает объяснение из шаблонов ru.json —
уже без пометки «подготовлено ИИ».

LLM крутится локально в Ollama (профиль ai в docker-compose), модель с открытыми весами.
"""

import json
import re
import urllib.request
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Any, Protocol

from risk import calc

COPY_PATH = Path(__file__).resolve().parents[1] / "copy" / "ru.json"
MAX_CHARS = 900


class OfferLike(Protocol):
    kind: str
    amount_rub: int
    term_months: int
    rate_pct: float


@cache
def texts() -> dict[str, Any]:
    return json.loads(COPY_PATH.read_text(encoding="utf-8"))


def _rub(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " ₽"


def facts(outcome: str, reason_codes: Iterable[str], offers: Iterable[OfferLike]) -> dict[str, Any]:
    """Всё, что можно сказать клиенту. Только это и уходит в LLM."""
    ru = texts()
    status = ru["status"].get(str(outcome), {})
    reasons = []
    for code in reason_codes:
        item = ru["reason_codes"].get(code)
        if item:
            reasons.append({"причина": item["client"], "что сделать": item.get("advice", "")})
    options = []
    for o in offers:
        alt = ru["alternatives"].get(str(o.kind), {})
        options.append(
            {
                "вариант": alt.get("title", str(o.kind)),
                "сумма": _rub(o.amount_rub),
                "срок, мес.": o.term_months,
                "ставка, %": o.rate_pct,
                "платёж в месяц": _rub(calc.annuity(o.amount_rub, o.term_months, o.rate_pct)),
            }
        )
    return {
        "решение": status.get("title", str(outcome)),
        "суть": status.get("now", ""),
        "причины": reasons,
        "варианты": options,
    }


def template(outcome: str, reason_codes: Iterable[str], offers: Iterable[OfferLike]) -> str:
    """Шаблонное объяснение — когда LLM нет или ответ не прошёл проверку."""
    f = facts(outcome, reason_codes, offers)
    parts = [f["суть"]] if f["суть"] else []
    if f["причины"]:
        parts.append("Что повлияло: " + " ".join(r["причина"] for r in f["причины"]))
        advice = [r["что сделать"] for r in f["причины"] if r["что сделать"]]
        if advice:
            parts.append("Что можно сделать: " + " ".join(advice))
    for o in f["варианты"]:
        parts.append(
            f"{o['вариант']}: {o['сумма']} на {o['срок, мес.']} мес. под {o['ставка, %']}%, "
            f"платёж {o['платёж в месяц']} в месяц."
        )
    return " ".join(p for p in parts if "{" not in p)


def prompt(f: dict[str, Any]) -> str:
    return (
        "Ты помогаешь банку объяснить предпринимателю решение по его заявке на кредит.\n"
        "Решение уже принято, ты его не меняешь и не обсуждаешь.\n"
        "Напиши 3–5 коротких предложений простым языком, обращайся на «вы», без приветствия.\n"
        "Используй только факты ниже. Не добавляй цифры, которых нет в фактах. "
        "Не обещай одобрение в будущем.\n\n"
        f"Факты:\n{json.dumps(f, ensure_ascii=False, indent=1)}"
    )


_NUMBER = re.compile(r"\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?")


def _numbers(text: str) -> set[str]:
    found = set()
    for raw in _NUMBER.findall(text):
        value = re.sub(r"[ \u00a0\u202f]", "", raw).replace(",", ".")
        found.add(value.rstrip("0").rstrip(".") if "." in value else value)
    return found


def _allowed_numbers(f: dict[str, Any]) -> set[str]:
    allowed = _numbers(json.dumps(f, ensure_ascii=False))
    for o in f["варианты"]:
        rub = int(o["сумма"].replace(" ", "").replace("₽", ""))
        for unit in (1_000_000, 1_000):
            allowed |= _numbers(f"{rub / unit:.2f}") | _numbers(f"{rub / unit:.1f}")
    return allowed


def is_safe(text: str, f: dict[str, Any]) -> bool:
    """Ответ не пустой, не длинный и без чисел, которых нет в фактах."""
    text = text.strip()
    if not text or len(text) > MAX_CHARS:
        return False
    return _numbers(text) <= _allowed_numbers(f)


def ask_llm(url: str, model: str, text: str, timeout: float) -> str:
    body = json.dumps(
        {
            "model": model,
            "prompt": text,
            "stream": False,
            "keep_alive": "30m",  # держать модель в памяти между заявками, иначе каждый раз грузится заново
            "options": {"temperature": 0.2, "num_predict": 250},
        }
    ).encode()
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"LLM_URL должен начинаться с http:// или https://: {url!r}")
    endpoint = url.rstrip("/") + "/api/generate"
    request = urllib.request.Request(endpoint, data=body, headers={"Content-Type": "application/json"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 — схема проверена выше
        return json.loads(response.read())["response"]


def explain(
    outcome: str,
    reason_codes: Iterable[str],
    offers: Iterable[OfferLike],
    *,
    llm_url: str | None,
    model: str,
    timeout: float = 25.0,
) -> str | None:
    """Текст от LLM или None, если LLM выключена, молчит или ответила недопустимо."""
    if not llm_url:
        return None
    f = facts(outcome, list(reason_codes), list(offers))
    try:
        answer = ask_llm(llm_url, model, prompt(f), timeout).strip()
    except (OSError, ValueError, KeyError):
        return None
    return answer if is_safe(answer, f) else None
