"""Каталог кредитных продуктов. Владелец — Risk & AI.

Сид и API берут продукты отсюда, а не копией. Поля верхнего уровня совпадают с таблицей
products (backend/app/models.py), менять их — через PR с ревью Backend Core.

Ставку здесь не храним, её считает policy.py. turnover_multiple — во сколько раз лимит
может быть больше месячного оборота.
"""

from typing import Any

# Лимит автоматического решения: выше — MANUAL_REVIEW (reason code AMOUNT_OVER_AUTO_LIMIT).
AUTO_DECISION_LIMIT_RUB = 10_000_000

PRODUCTS: list[dict[str, Any]] = [
    {
        "code": "EXPRESS",
        "name": "Экспресс-кредит",
        "description": "Быстрые деньги на текущие нужды бизнеса, решение онлайн.",
        "min_amount_rub": 300_000,
        "max_amount_rub": 10_000_000,
        "min_term_months": 3,
        "max_term_months": 36,
        "min_business_age_months": 6,
        "risk_params": {
            "spread_pp": 6.0,
            "allowed_grades": ["A", "B", "C"],
            "auto_decision_limit_rub": AUTO_DECISION_LIMIT_RUB,
            "turnover_multiple": 3,
            "collateral_required": False,
        },
    },
    {
        "code": "OVERDRAFT",
        "name": "Овердрафт",
        "description": "Закрывает кассовые разрывы: лимит зависит от оборотов по счёту.",
        "min_amount_rub": 100_000,
        "max_amount_rub": 30_000_000,
        "min_term_months": 1,
        "max_term_months": 12,
        "min_business_age_months": 6,
        "risk_params": {
            "spread_pp": 5.0,
            "allowed_grades": ["A", "B", "C", "D"],
            "auto_decision_limit_rub": AUTO_DECISION_LIMIT_RUB,
            "turnover_multiple": 1,
            "collateral_required": False,
        },
    },
    {
        "code": "CREDIT_LINE",
        "name": "Кредитная линия",
        "description": "Оборотные средства под сезон или контракт: берёте частями в пределах лимита.",
        "min_amount_rub": 500_000,
        "max_amount_rub": 30_000_000,
        "min_term_months": 6,
        "max_term_months": 18,
        "min_business_age_months": 12,
        "risk_params": {
            "spread_pp": 5.5,
            "allowed_grades": ["A", "B", "C"],
            "auto_decision_limit_rub": AUTO_DECISION_LIMIT_RUB,
            "turnover_multiple": 3,
            "collateral_required": False,
        },
    },
    {
        "code": "DEVELOPMENT",
        "name": "Кредит на развитие",
        "description": "Покупка оборудования и крупные проекты, с залогом или поручительством.",
        "min_amount_rub": 500_000,
        "max_amount_rub": 150_000_000,
        "min_term_months": 12,
        "max_term_months": 120,
        "min_business_age_months": 12,
        "risk_params": {
            "spread_pp": 4.0,
            "allowed_grades": ["A", "B", "C", "D"],
            "auto_decision_limit_rub": AUTO_DECISION_LIMIT_RUB,
            "turnover_multiple": 3,
            "collateral_required": True,
        },
    },
]


PRODUCTS_BY_CODE: dict[str, dict[str, Any]] = {p["code"]: p for p in PRODUCTS}


def get_product(code: str) -> dict[str, Any]:
    return PRODUCTS_BY_CODE[code]
