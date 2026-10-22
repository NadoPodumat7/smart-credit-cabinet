"""Признаки заявки. Владелец — Risk & AI.

Platform собирает ответы источников и вызывает build_features(). Бэкенд сохраняет
to_dict() как снимок, чтобы потом пересчитать решение и получить то же самое.
Ключи источников те же, что в data/personas.yaml.
"""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from datetime import date
from enum import StrEnum
from typing import Any

SOURCE_KEYS = ("egrul", "pb", "bki", "fssp", "kad", "efrsb", "sanctions", "turnover")


class CreditHistory(StrEnum):
    CLEAN = "clean"
    NONE = "none"
    OVERDUE_LT30 = "overdue_lt30"  # просрочки до 30 дней
    OVERDUE_30P = "overdue_30p"


class IndustryRisk(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class Features:
    """Деньги в рублях, сроки в месяцах. В комментарии — откуда берём."""

    entity_type: str  # LLC или IE, ЕГРЮЛ
    okved: str  # ЕГРЮЛ
    industry_risk: IndustryRisk  # по ОКВЭД
    company_active: bool  # ЕГРЮЛ
    business_age_months: int  # ЕГРЮЛ, с даты регистрации
    avg_monthly_turnover_rub: int  # обороты по счёту + выписки, если клиент прислал
    declared_monthly_revenue_rub: int  # анкета
    current_loans_payment_rub: int  # БКИ, если нет — анкета
    credit_history: CreditHistory  # БКИ
    bki_overdue_days_max: int  # БКИ
    bki_inquiries_30d: int  # БКИ
    tax_debt_rub: int  # Прозрачный бизнес
    data_unreliable: bool  # Прозрачный бизнес: массовый адрес, директор и т.п.
    lawsuits_sum_rub: int  # КАД
    fssp_proceedings: int  # ФССП
    bankruptcy_record: bool  # ЕФРСБ
    stop_list_hit: bool  # стоп-лист
    bki_consent: bool  # анкета

    @property
    def turnover_mismatch(self) -> float:
        """Насколько заявленная выручка больше реальных оборотов (доля)."""
        declared = self.declared_monthly_revenue_rub
        if declared <= 0 or declared <= self.avg_monthly_turnover_rub:
            return 0.0
        return (declared - self.avg_monthly_turnover_rub) / declared

    def to_dict(self) -> dict[str, Any]:
        return {
            key: str(value) if isinstance(value, StrEnum) else value for key, value in asdict(self).items()
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Features":
        values = {f.name: data[f.name] for f in fields(cls)}
        values["credit_history"] = CreditHistory(values["credit_history"])
        values["industry_risk"] = IndustryRisk(values["industry_risk"])
        return cls(**values)


def months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)


def build_features(
    sources: Mapping[str, Mapping[str, Any]],
    application: Mapping[str, Any],
    as_of: date,
    extra_turnover_rub: int = 0,
) -> Features:
    """extra_turnover_rub — оборот из выписок, которые клиент прислал на дозапрос."""
    missing = [key for key in SOURCE_KEYS if key not in sources]
    if missing:
        raise KeyError(f"Нет ответов источников: {', '.join(missing)}")

    egrul, pb, bki = sources["egrul"], sources["pb"], sources["bki"]
    consents = application.get("consents") or {}
    bki_consent = consents.get("bki") or {}
    loans_payment = bki.get("current_monthly_payments")
    if loans_payment is None:
        loans_payment = application.get("current_loans_payment_rub") or 0

    return Features(
        entity_type=egrul["type"],
        okved=egrul["okved"],
        industry_risk=IndustryRisk(str(egrul["okved_risk"]).lower()),
        company_active=egrul["status"] == "ACTIVE",
        business_age_months=months_between(date.fromisoformat(egrul["registration_date"]), as_of),
        avg_monthly_turnover_rub=int(sources["turnover"]["avg_monthly"]) + extra_turnover_rub,
        declared_monthly_revenue_rub=int(application.get("declared_monthly_revenue_rub") or 0),
        current_loans_payment_rub=int(loans_payment),
        credit_history=CreditHistory(str(bki["history"]).lower()),
        bki_overdue_days_max=int(bki.get("overdue_days_max") or 0),
        bki_inquiries_30d=int(bki.get("requests_30d") or 0),
        tax_debt_rub=int(pb.get("tax_debt") or 0),
        data_unreliable=bool(pb.get("mass_address") or pb.get("mass_director") or pb.get("unreliable")),
        lawsuits_sum_rub=int(sources["kad"].get("claims_sum") or 0),
        fssp_proceedings=int(sources["fssp"].get("proceedings") or 0),
        bankruptcy_record=bool(sources["efrsb"].get("records")),
        stop_list_hit=bool(sources["sanctions"].get("hit")),
        bki_consent=bool(bki_consent.get("given")),
    )
