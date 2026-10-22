from datetime import date

import pytest

from risk.calc import annuity, calculate, schedule

START = date(2026, 10, 31)


def test_annuity_known_value() -> None:
    # 3 000 000 ₽ на 24 мес. под 21,5% — формула аннуитета
    assert annuity(3_000_000, 24, 21.5) == 154_895


@pytest.mark.parametrize(
    "amount,term,rate", [(3_000_000, 24, 21.5), (1_600_000, 36, 25.5), (25_000_000, 60, 19.5)]
)
def test_schedule_sums_to_amount_and_ends_at_zero(amount: int, term: int, rate: float) -> None:
    rows = schedule(amount, term, rate, START)
    assert len(rows) == term
    assert sum(r["principal_rub"] for r in rows) == amount
    assert rows[-1]["balance_rub"] == 0
    assert all(r["payment_rub"] == r["principal_rub"] + r["interest_rub"] for r in rows)


def test_calculate_totals_match_schedule() -> None:
    result = calculate(3_000_000, 24, 21.5, START)
    assert result["total_rub"] == sum(r["payment_rub"] for r in result["schedule"])
    assert result["overpayment_rub"] == result["total_rub"] - 3_000_000


def test_month_end_dates() -> None:
    rows = schedule(1_000_000, 4, 20, date(2026, 1, 31))
    assert [r["date"] for r in rows] == ["2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]


def test_invalid_input() -> None:
    with pytest.raises(ValueError):
        annuity(0, 12, 20)
