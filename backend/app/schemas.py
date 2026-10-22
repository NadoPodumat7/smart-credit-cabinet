"""Входные схемы запросов (Pydantic). Ответы собираются в app/views.py по backend/openapi.yaml,
контрактные тесты сверяют их со схемами спеки."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ProductCode = Literal["EXPRESS", "OVERDRAFT", "CREDIT_LINE", "DEVELOPMENT"]
Goal = Literal["cash_gap", "working", "equipment", "other"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(Input):
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class CalculationRequest(Input):
    amount_rub: int = Field(ge=1)
    term_months: int = Field(ge=1)
    rate_pct: float | None = Field(default=None, gt=0, lt=100)


class Collateral(Input):
    type: Literal["REAL_ESTATE", "VEHICLES", "EQUIPMENT", "OTHER"]
    value_rub: int = Field(ge=0)
    description: str | None = Field(default=None, max_length=500)


class ConsentInput(Input):
    given: bool


class Consents(Input):
    bki: ConsentInput | None = None
    pd: ConsentInput | None = None


class ApplicationForm(Input):
    product_code: ProductCode | None = None
    amount_rub: int | None = Field(default=None, ge=1)
    term_months: int | None = Field(default=None, ge=1)
    purpose: str | None = Field(default=None, max_length=500)
    goal: Goal | None = None
    declared_monthly_revenue_rub: int | None = Field(default=None, ge=0)
    current_loans_payment_rub: int | None = Field(default=None, ge=0)
    collateral: Collateral | None = None
    consents: Consents | None = None


class VersionedCommand(Input):
    version: int = Field(ge=1)


class ApplicationPatch(ApplicationForm):
    version: int = Field(ge=1)


class InfoRequestResponse(VersionedCommand):
    text: str | None = Field(default=None, max_length=2000)
    document_ids: list[str] = Field(default_factory=list)


class SignRequest(VersionedCommand):
    code: str = Field(pattern=r"^\d{6}$")


class InfoRequestCreate(Input):
    what: str = Field(min_length=1, max_length=64)
    kind: Literal["DOCUMENT", "TEXT"]
    comment: str = Field(min_length=1, max_length=2000)
    due_in_days: int = Field(default=3, ge=1, le=30)


class BankInfoRequestCreate(InfoRequestCreate):
    version: int = Field(ge=1)


class OfferDraft(Input):
    kind: Literal["REQUESTED", "SMALLER_AMOUNT", "LONGER_TERM", "OTHER_PRODUCT", "UMBRELLA_MSP"]
    product_code: ProductCode
    amount_rub: int = Field(ge=1)
    term_months: int = Field(ge=1)
    umbrella_guarantee: bool = False


class PolicyUpdate(Input):
    # Только изменённые параметры: остальные берутся из активной версии.
    params: dict[str, Any] = Field(min_length=1)
    comment: str = Field(min_length=1, max_length=2000)


class ManualDecisionRequest(VersionedCommand):
    outcome: Literal["APPROVED", "COUNTER_OFFER", "REJECTED", "INFO_REQUESTED"]
    comment: str = Field(min_length=1, max_length=2000)
    reason_codes: list[str] = Field(default_factory=list)
    offers: list[OfferDraft] = Field(default_factory=list)
    info_request: InfoRequestCreate | None = None
