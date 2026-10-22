"""Тесты калькулятора платежей."""

from datetime import date
from decimal import Decimal

import pytest

from risk import calc


@pytest.mark.parametrize(
    ("amount", "term", "rate"),
    [(3_000_000, 24, 22.5), (1_600_000, 36, 23.5), (25_000_000, 60, 17.0), (100_000, 1, 19.0)],
)
def test_annuity_matches_formula(amount: int, term: int, rate: float) -> None:
    r = Decimal(str(rate)) / 1200
    expected = Decimal(amount) * r / (1 - (1 + r) ** -term)
    assert abs(calc.annuity(amount, term, rate) - expected) <= Decimal("0.5")


def test_annuity_known_value() -> None:
    # пример из openapi.yaml
    assert calc.annuity(3_000_000, 24, 22.5) == 156_376


def test_zero_rate_splits_evenly() -> None:
    assert calc.annuity(1_200_000, 12, 0) == 100_000
    assert calc.overpayment(1_200_000, 12, 0) == 0


@pytest.mark.parametrize(
    ("amount", "term", "rate"), [(3_000_000, 24, 22.5), (777_777, 7, 31.3), (500_000, 120, 15)]
)
def test_schedule_repays_exactly(amount: int, term: int, rate: float) -> None:
    rows = calc.schedule(amount, term, rate, date(2026, 10, 23))

    assert len(rows) == term
    assert sum(row["principal_rub"] for row in rows) == amount
    assert rows[-1]["balance_rub"] == 0
    assert all(row["payment_rub"] == row["principal_rub"] + row["interest_rub"] for row in rows)
    # последний платёж может отличаться на пару рублей
    assert {row["payment_rub"] for row in rows[:-1]} == {calc.annuity(amount, term, rate)}
    assert abs(rows[-1]["payment_rub"] - rows[0]["payment_rub"]) <= term


def test_schedule_dates_monthly_from_issue_date() -> None:
    rows = calc.schedule(1_000_000, 3, 20, date(2026, 1, 31))
    assert [row["date"] for row in rows] == ["2026-02-28", "2026-03-31", "2026-04-30"]


def test_overpayment_is_total_minus_amount() -> None:
    result = calc.calculate(3_000_000, 24, 22.5, date(2026, 10, 23))

    assert result["total_rub"] == sum(row["payment_rub"] for row in result["schedule"])
    assert result["overpayment_rub"] == result["total_rub"] - 3_000_000
    assert result["overpayment_rub"] == calc.overpayment(3_000_000, 24, 22.5)
    assert result["schedule"][0]["date"] == "2026-11-23"


def test_calculate_without_start_has_no_schedule() -> None:
    assert "schedule" not in calc.calculate(3_000_000, 24, 22.5)


@pytest.mark.parametrize(("payment", "term", "rate"), [(110_000, 24, 23.5), (156_376, 24, 22.5), (1, 12, 20)])
def test_max_amount_for_payment_is_inverse(payment: int, term: int, rate: float) -> None:
    amount = calc.max_amount_for_payment(payment, term, rate)

    assert calc.annuity(amount, term, rate) <= payment
    assert calc.annuity(amount + 1_000, term, rate) > payment


@pytest.mark.parametrize(("amount", "term", "rate"), [(0, 12, 20), (1_000, 0, 20), (1_000, 12, -1)])
def test_invalid_input_rejected(amount: int, term: int, rate: float) -> None:
    with pytest.raises(ValueError):
        calc.annuity(amount, term, rate)
