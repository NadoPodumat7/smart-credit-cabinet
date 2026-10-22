"""Калькулятор платежей. Владелец — Risk & AI.

Им пользуются и калькулятор на сайте, и оферта, и договор, чтобы цифры везде совпадали.
Всё округляем до рубля. Последний платёж закрывает остаток, поэтому может отличаться
от остальных на пару рублей. Овердрафт и кредитную линию пока считаем как обычный аннуитет.
"""

import calendar
from datetime import date
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Any


def _check(amount_rub: int, term_months: int, rate_pct: float) -> None:
    if amount_rub <= 0:
        raise ValueError(f"Сумма должна быть положительной: {amount_rub}")
    if term_months <= 0:
        raise ValueError(f"Срок должен быть положительным: {term_months}")
    if rate_pct < 0:
        raise ValueError(f"Ставка не может быть отрицательной: {rate_pct}")


def _rub(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def monthly_rate(rate_pct: float) -> Decimal:
    return Decimal(str(rate_pct)) / 1200


def _annuity_factor(term_months: int, rate_pct: float) -> Decimal:
    r = monthly_rate(rate_pct)
    if r == 0:
        return Decimal(term_months)
    return (1 - (1 + r) ** -term_months) / r


def annuity(amount_rub: int, term_months: int, rate_pct: float) -> int:
    _check(amount_rub, term_months, rate_pct)
    return _rub(Decimal(amount_rub) / _annuity_factor(term_months, rate_pct))


def max_amount_for_payment(payment_rub: int, term_months: int, rate_pct: float) -> int:
    """Максимальная сумма, которую можно взять при таком платеже."""
    if payment_rub <= 0:
        return 0
    _check(1, term_months, rate_pct)
    amount = int(
        (Decimal(payment_rub) * _annuity_factor(term_months, rate_pct)).to_integral_value(ROUND_FLOOR)
    )
    # из-за округления платёж может выйти на рубль больше
    while amount > 0 and annuity(amount, term_months, rate_pct) > payment_rub:
        amount -= 1
    return amount


def add_months(start: date, months: int) -> date:
    """31 января + 1 месяц = 28 февраля."""
    month_index = start.month - 1 + months
    year, month = start.year + month_index // 12, month_index % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def schedule(amount_rub: int, term_months: int, rate_pct: float, start: date) -> list[dict[str, Any]]:
    """Строки графика в формате ScheduleItem из openapi.yaml."""
    payment = annuity(amount_rub, term_months, rate_pct)
    r = monthly_rate(rate_pct)
    balance = amount_rub
    rows = []
    for n in range(1, term_months + 1):
        interest = _rub(balance * r)
        principal = balance if n == term_months else min(payment - interest, balance)
        balance -= principal
        rows.append(
            {
                "n": n,
                "date": add_months(start, n).isoformat(),
                "payment_rub": principal + interest,
                "principal_rub": principal,
                "interest_rub": interest,
                "balance_rub": balance,
            }
        )
    return rows


def overpayment(amount_rub: int, term_months: int, rate_pct: float) -> int:
    rows = schedule(amount_rub, term_months, rate_pct, date(2000, 1, 1))
    return sum(row["payment_rub"] for row in rows) - amount_rub


def calculate(
    amount_rub: int, term_months: int, rate_pct: float, start: date | None = None
) -> dict[str, Any]:
    """Ответ для /products/{code}/calculate. График — только если передана дата выдачи."""
    rows = schedule(amount_rub, term_months, rate_pct, start or date(2000, 1, 1))
    total = sum(row["payment_rub"] for row in rows)
    result: dict[str, Any] = {
        "amount_rub": amount_rub,
        "term_months": term_months,
        "rate_pct": rate_pct,
        "monthly_payment_rub": rows[0]["payment_rub"],
        "overpayment_rub": total - amount_rub,
        "total_rub": total,
    }
    if start is not None:
        result["schedule"] = rows
    return result
