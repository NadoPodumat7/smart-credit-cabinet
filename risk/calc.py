"""Калькулятор аннуитета и графика платежей. Владелец — Risk & AI.

ЧЕРНОВИК от Backend Core по правилу 30 минут: один и тот же расчёт в калькуляторе,
оферте и договоре. Деньги — целые рубли; округление остатка уходит в последний платёж,
поэтому сумма основного долга по графику равна сумме кредита, а остаток в конце — ноль.
"""

import calendar
from datetime import date
from typing import Any


def _monthly_rate(rate_pct: float) -> float:
    return rate_pct / 1200


def annuity(amount_rub: int, term_months: int, rate_pct: float) -> int:
    """Ежемесячный аннуитетный платёж, рубли."""
    if amount_rub <= 0 or term_months <= 0:
        raise ValueError("Сумма и срок должны быть положительными")
    r = _monthly_rate(rate_pct)
    if r == 0:
        return round(amount_rub / term_months)
    return round(amount_rub * r / (1 - (1 + r) ** -term_months))


def _add_months(start: date, months: int) -> date:
    month = start.month - 1 + months
    year, month = start.year + month // 12, month % 12 + 1
    # 31 января + 1 месяц → 28/29 февраля
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def schedule(amount_rub: int, term_months: int, rate_pct: float, start: date) -> list[dict[str, Any]]:
    """График: n, date, payment_rub, principal_rub, interest_rub, balance_rub (схема ScheduleItem)."""
    payment = annuity(amount_rub, term_months, rate_pct)
    r = _monthly_rate(rate_pct)
    balance = amount_rub
    rows = []
    for n in range(1, term_months + 1):
        interest = round(balance * r)
        principal = balance if n == term_months else min(payment - interest, balance)
        balance -= principal
        rows.append(
            {
                "n": n,
                "date": _add_months(start, n).isoformat(),
                "payment_rub": principal + interest,
                "principal_rub": principal,
                "interest_rub": interest,
                "balance_rub": balance,
            }
        )
    return rows


def calculate(amount_rub: int, term_months: int, rate_pct: float, start: date) -> dict[str, Any]:
    """Сводка для калькулятора и оферты (схема Calculation)."""
    rows = schedule(amount_rub, term_months, rate_pct, start)
    total = sum(row["payment_rub"] for row in rows)
    return {
        "amount_rub": amount_rub,
        "term_months": term_months,
        "rate_pct": rate_pct,
        "monthly_payment_rub": annuity(amount_rub, term_months, rate_pct),
        "overpayment_rub": total - amount_rub,
        "total_rub": total,
        "schedule": rows,
    }
