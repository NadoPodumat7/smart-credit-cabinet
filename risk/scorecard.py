"""Экспертная scorecard v1: 10 факторов, максимум 500 баллов. Владелец — Risk & AI.

Больше баллов — меньше риск. Баллы подобраны так, чтобы персоны из data/personas.yaml
получали свои ожидаемые оценки. В субботу рядом появится v2 на логистической регрессии.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from risk.features import CreditHistory, Features, IndustryRisk

MODEL_VERSION = "scorecard-v1"

# ниже 200 — рейтинг E
GRADE_CUTOFFS: tuple[tuple[str, int], ...] = (("A", 420), ("B", 350), ("C", 280), ("D", 200))

# вероятность дефолта на год, пока на глаз; в v2 посчитаем по данным
GRADE_PD: dict[str, float] = {"A": 0.01, "B": 0.025, "C": 0.06, "D": 0.12, "E": 0.25}


@dataclass(frozen=True, slots=True)
class Bin:
    upto: float  # верхняя граница интервала, включительно
    points: int
    reason_code: str | None = None


@dataclass(frozen=True, slots=True)
class Factor:
    name: str
    bins: tuple[Bin, ...]
    value: Callable[[Features, float], float | str]

    @property
    def max_points(self) -> int:
        return max(b.points for b in self.bins)

    def bin_for(self, value: float | str) -> Bin:
        for b in self.bins:
            if value <= b.upto:
                return b
        raise ValueError(f"Значение {value!r} фактора {self.name} не попало ни в один интервал")


@dataclass(frozen=True, slots=True)
class CategoricalFactor:
    name: str
    points: dict[str, tuple[int, str | None]]
    value: Callable[[Features, float], float | str]

    @property
    def max_points(self) -> int:
        return max(points for points, _ in self.points.values())

    def bin_for(self, value: float | str) -> Bin:
        points, code = self.points[str(value)]
        return Bin(math.inf, points, code)


INF = math.inf


def _lawsuits_to_revenue(f: Features, _: float) -> float:
    if f.lawsuits_sum_rub == 0:
        return 0.0
    annual = 12 * f.avg_monthly_turnover_rub
    return f.lawsuits_sum_rub / annual if annual > 0 else INF


FACTORS: tuple[Factor | CategoricalFactor, ...] = (
    Factor(
        "business_age_months",
        (
            Bin(5, 0, "BUSINESS_AGE_SHORT"),
            Bin(11, 20, "BUSINESS_AGE_SHORT"),
            Bin(35, 45, "BUSINESS_AGE_SHORT"),
            Bin(INF, 70),
        ),
        lambda f, _: f.business_age_months,
    ),
    Factor(
        "avg_monthly_turnover_rub",
        (
            Bin(499_999, 10, "LOW_TURNOVER"),
            Bin(999_999, 30),
            Bin(9_999_999, 55),
            Bin(INF, 70),
        ),
        lambda f, _: f.avg_monthly_turnover_rub,
    ),
    Factor(
        "debt_load",
        (
            Bin(0.20, 80),
            Bin(0.30, 60),
            Bin(0.40, 40),
            Bin(0.60, 20, "HIGH_DEBT_LOAD"),
            Bin(INF, 0, "HIGH_DEBT_LOAD"),
        ),
        lambda _, debt_load: debt_load,
    ),
    CategoricalFactor(
        "credit_history",
        {
            CreditHistory.CLEAN: (90, None),
            CreditHistory.NONE: (50, "NO_CREDIT_HISTORY"),
            CreditHistory.OVERDUE_LT30: (30, "BKI_DELINQUENCY_LT30"),
            CreditHistory.OVERDUE_30P: (0, "BKI_DELINQUENCY_30P"),
        },
        lambda f, _: f.credit_history,
    ),
    Factor("tax_debt_rub", (Bin(0, 40), Bin(INF, 0, "TAX_DEBT")), lambda f, _: f.tax_debt_rub),
    Factor(
        "lawsuits_to_revenue",
        (Bin(0, 40), Bin(0.10, 20), Bin(INF, 0, "LAWSUITS")),
        _lawsuits_to_revenue,
    ),
    Factor(
        "fssp_proceedings", (Bin(0, 30), Bin(INF, 0, "FSSP_PROCEEDINGS")), lambda f, _: f.fssp_proceedings
    ),
    CategoricalFactor(
        "industry_risk",
        {
            IndustryRisk.LOW: (40, None),
            IndustryRisk.MEDIUM: (25, None),
            IndustryRisk.HIGH: (5, "INDUSTRY_RISK_HIGH"),
        },
        lambda f, _: f.industry_risk,
    ),
    Factor(
        "bki_inquiries_30d",
        (Bin(2, 20), Bin(5, 10), Bin(INF, 0, "MANY_BKI_REQUESTS")),
        lambda f, _: f.bki_inquiries_30d,
    ),
    Factor(
        "turnover_mismatch",
        (Bin(0.20, 20), Bin(0.50, 10), Bin(INF, 0, "TURNOVER_MISMATCH")),
        lambda f, _: f.turnover_mismatch,
    ),
)

MAX_SCORE = sum(f.max_points for f in FACTORS)


@dataclass(frozen=True, slots=True)
class FactorPoints:
    factor: str
    value: float | str | None
    points: int
    max_points: int
    reason_code: str | None


def _display(value: float | str) -> float | str | None:
    if isinstance(value, str):
        return str(value)
    if isinstance(value, float):
        return round(value, 4) if math.isfinite(value) else None
    return value


def score_factors(features: Features, debt_load: float) -> list[FactorPoints]:
    result = []
    for factor in FACTORS:
        value = factor.value(features, debt_load)
        b = factor.bin_for(value)
        result.append(FactorPoints(factor.name, _display(value), b.points, factor.max_points, b.reason_code))
    return result


def reason_codes(points: list[FactorPoints]) -> list[str]:
    """Причины, начиная с тех, где потеряно больше всего баллов."""
    adverse = [p for p in points if p.reason_code]
    adverse.sort(key=lambda p: p.max_points - p.points, reverse=True)
    return [p.reason_code for p in adverse if p.reason_code]


def grade_for(score: int) -> str:
    for grade, cutoff in GRADE_CUTOFFS:
        if score >= cutoff:
            return grade
    return "E"
