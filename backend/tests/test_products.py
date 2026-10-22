"""Каталог продуктов согласован с персонами: ни одна демо-заявка не падает на валидации лимитов."""

import json
from datetime import date
from pathlib import Path

import pytest

from app import seed
from risk.products import PRODUCTS

BY_CODE = {p["code"]: p for p in PRODUCTS}
PERSONAS = seed.load_personas(seed.personas_path())
# День сдачи: срок бизнеса считаем на него, чтобы тест не зависел от даты запуска.
DEMO_DATE = date(2026, 10, 26)


def months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p["id"])
def test_persona_application_fits_product(persona: dict) -> None:
    app = persona["application"]
    product = BY_CODE[app["product"]]

    assert product["min_amount_rub"] <= app["amount"] <= product["max_amount_rub"]
    assert product["min_term_months"] <= app["term_months"] <= product["max_term_months"]


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p["id"])
def test_persona_business_age_fits_product(persona: dict) -> None:
    product = BY_CODE[persona["application"]["product"]]
    registered = date.fromisoformat(persona["egrul"]["registration_date"])

    assert months_between(registered, DEMO_DATE) >= product["min_business_age_months"]


def test_product_codes_match_copy() -> None:
    copy = json.loads((Path(__file__).resolve().parents[2] / "copy" / "ru.json").read_text(encoding="utf-8"))
    assert set(BY_CODE) == set(copy["product"])
