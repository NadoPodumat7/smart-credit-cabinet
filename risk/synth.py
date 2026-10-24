"""Синтетические компании для обучения и проверки модели. Владелец — Risk & AI.

Реальных кредитных историй у нас нет, поэтому данные генерируем сами. В каждую компанию
заложено скрытое «здоровье бизнеса»: от него зависят и наблюдаемые признаки (оборот,
история в БКИ, долги), и вероятность дефолта. Плюс шум, который модель увидеть не может.
Так у модели есть что находить, но идеально предсказать дефолт нельзя, как и в жизни.

Компания выдаётся в том же виде, что ответы моков и анкета, и проходит через
build_features() — модель учится ровно на тех признаках, что видит в проде.

Запуск:
    python -m risk.synth companies   # перегенерировать data/companies.yaml для моков
"""

import math
import random
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from risk.api import LoanRequest
from risk.calc import add_months, annuity
from risk.features import Features, build_features
from risk.policy import stop_factors
from risk.products import get_product
from shared.validators import INN_IE_WEIGHTS_11, INN_IE_WEIGHTS_12, INN_LLC_WEIGHTS

SEED = 2026
AS_OF = date(2026, 10, 26)

# ОКВЭД и отраслевой риск: (код, риск, вес при выборе).
OKVEDS = [
    ("62.01", "LOW", 4),  # разработка ПО
    ("69.20", "LOW", 3),  # бухгалтерия, аудит
    ("71.12", "LOW", 2),  # инженерные изыскания
    ("85.41", "LOW", 1),  # доп. образование
    ("46.90", "MEDIUM", 4),  # оптовая торговля
    ("49.41", "MEDIUM", 4),  # грузоперевозки
    ("56.10", "MEDIUM", 3),  # кафе, рестораны
    ("25.62", "MEDIUM", 2),  # металлообработка
    ("10.71", "MEDIUM", 2),  # хлебопекарни
    ("43.21", "MEDIUM", 2),  # электромонтаж
    ("47.11", "HIGH", 3),  # розничная торговля
    ("41.20", "HIGH", 2),  # строительство зданий
    ("68.10", "HIGH", 1),  # операции с недвижимостью
]

# Продукт, вес при выборе, типичные сроки.
PRODUCT_MIX = [
    ("EXPRESS", 5, (12, 18, 24, 36)),
    ("CREDIT_LINE", 2, (6, 12, 18)),
    ("OVERDRAFT", 2, (3, 6, 12)),
    ("DEVELOPMENT", 1, (24, 36, 60, 84)),
]

HISTORY_EFFECT = {"CLEAN": 0.0, "NONE": 0.45, "OVERDUE_LT30": 0.9, "OVERDUE_30P": 1.7}
INDUSTRY_EFFECT = {"LOW": -0.3, "MEDIUM": 0.0, "HIGH": 0.5}
BASE_LOGIT = -4.4  # подобран так, чтобы дефолтов было около 6%


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def _pick(rng: random.Random, items: list[tuple], weight_at: int) -> tuple:
    return rng.choices(items, weights=[item[weight_at] for item in items])[0]


def _poisson(rng: random.Random, lam: float) -> int:
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def inn_llc(rng: random.Random) -> str:
    body = "77" + "".join(str(rng.randrange(10)) for _ in range(7))
    return body + str(sum(int(d) * w for d, w in zip(body, INN_LLC_WEIGHTS, strict=True)) % 11 % 10)


def inn_ie(rng: random.Random) -> str:
    body = "77" + "".join(str(rng.randrange(10)) for _ in range(8))
    body += str(sum(int(d) * w for d, w in zip(body, INN_IE_WEIGHTS_11, strict=True)) % 11 % 10)
    return body + str(sum(int(d) * w for d, w in zip(body, INN_IE_WEIGHTS_12, strict=True)) % 11 % 10)


def ogrn(rng: random.Random, year: int, ie: bool) -> str:
    body = (
        ("3" if ie else "1")
        + f"{year % 100:02d}"
        + "77"
        + "".join(str(rng.randrange(10)) for _ in range(9 if ie else 7))
    )
    return body + str(int(body) % (13 if ie else 11) % 10)


@dataclass(frozen=True, slots=True)
class Sample:
    """Одна заявка: признаки, параметры кредита и что случилось за год."""

    features: Features
    request: LoanRequest
    default: bool
    true_pd: float


def company(rng: random.Random, period: int = 0) -> tuple[dict[str, Any], dict[str, Any], float]:
    """Ответы источников, анкета и истинная вероятность дефолта одной компании.

    period=1 — «следующий квартал»: обороты чуть выросли, компании моложе, запросов в БКИ
    больше. Нужен, чтобы проверить стабильность модели (PSI).
    """
    health = rng.gauss(0, 1)
    ie = rng.random() < 0.4

    age = int(math.exp(rng.gauss(3.4 + 0.3 * health - 0.15 * period, 0.8)))
    age = max(1, min(age, 300))
    reg = add_months(AS_OF, -age - 1)
    okved, okved_risk, _ = _pick(rng, OKVEDS, 2)

    turnover = math.exp(rng.gauss(13.9 + 0.35 * health + 0.15 * math.log1p(age / 12), 0.9))
    turnover *= 1.08 if period else 1.0
    turnover = int(max(50_000, min(turnover, 200_000_000)) // 1000 * 1000)

    declared = turnover * (1 + abs(rng.gauss(0, 0.08)))
    if rng.random() < _sigmoid(-2.6 - 0.7 * health):
        declared = turnover * rng.uniform(1.6, 3.0)  # завышает выручку или держит обороты в другом банке
    declared = int(declared // 10_000 * 10_000)

    has_loans = rng.random() < 0.55
    payments = int(turnover * max(0.0, rng.gauss(0.12 - 0.04 * health, 0.08))) if has_loans else 0
    payments = payments // 1000 * 1000

    if not has_loans and rng.random() < 0.5:
        history, overdue = "NONE", 0
    else:
        s = health + rng.gauss(0, 0.7)
        if s > -0.6:
            history, overdue = "CLEAN", 0
        elif s > -1.6:
            history, overdue = "OVERDUE_LT30", rng.randint(1, 29)
        else:
            history, overdue = "OVERDUE_30P", rng.randint(30, 120)
    inquiries = min(_poisson(rng, math.exp(0.3 - 0.4 * health) * (1.25 if period else 1.0)), 15)

    tax_debt = int(turnover * rng.uniform(0.01, 0.2)) if rng.random() < _sigmoid(-2.2 - 0.8 * health) else 0
    claims = 0
    if rng.random() < _sigmoid(-2.0 - 0.6 * health):
        claims = int(12 * turnover * math.exp(rng.gauss(-3.0, 1.0)))
    fssp = rng.randint(1, 3) if rng.random() < _sigmoid(-2.8 - 0.8 * health) else 0

    code, _, terms = _pick(rng, PRODUCT_MIX, 1)
    product = get_product(code)
    term = rng.choice(terms)
    amount = turnover * rng.uniform(0.3, 1.3 * product["risk_params"]["turnover_multiple"])
    amount = int(max(product["min_amount_rub"], min(amount, product["max_amount_rub"])) // 100_000 * 100_000)
    collateral = None
    if product["risk_params"]["collateral_required"]:
        collateral = {"type": "REAL_ESTATE", "value_rub": int(amount * rng.uniform(1.0, 1.6))}

    sources = {
        "egrul": {
            "type": "IE" if ie else "LLC",
            "registration_date": reg.isoformat(),
            "status": "ACTIVE" if rng.random() > 0.005 else "LIQUIDATED",
            "okved": okved,
            "okved_risk": okved_risk,
        },
        "pb": {
            "mass_address": rng.random() < 0.02,
            "mass_director": rng.random() < 0.01,
            "unreliable": False,
            "tax_debt": tax_debt,
        },
        "bki": {
            "history": history,
            "current_monthly_payments": payments,
            "overdue_days_max": overdue,
            "requests_30d": inquiries,
        },
        "fssp": {"proceedings": fssp},
        "kad": {"claims_sum": claims},
        "efrsb": {"records": rng.random() < 0.005},
        "sanctions": {"hit": rng.random() < 0.003},
        "turnover": {"avg_monthly": turnover, "months_analyzed": 12},
    }
    form = {
        "product_code": code,
        "amount_rub": amount,
        "term_months": term,
        "declared_monthly_revenue_rub": declared,
        "collateral": collateral,
        "consents": {"bki": {"given": True}},
    }

    # Истинная вероятность дефолта на год. Модель её не знает: видит только признаки,
    # а часть здоровья бизнеса (health) остаётся скрытой.
    load = (payments + annuity(amount, term, 22.0)) / turnover
    annual = 12 * turnover
    logit = (
        BASE_LOGIT
        - 0.5 * math.log(age / 24)
        - 0.25 * math.log(turnover / 1_000_000)
        + 2.2 * max(load - 0.25, 0)
        + HISTORY_EFFECT[history]
        + (0.8 if tax_debt else 0)
        + (0.3 if claims else 0)
        + (0.7 if claims > 0.1 * annual else 0)
        + (0.9 if fssp else 0)
        + INDUSTRY_EFFECT[okved_risk]
        + 0.12 * inquiries
        + 1.2 * max((declared - turnover) / declared - 0.2, 0)
        - 0.6 * health
    )
    return sources, form, _sigmoid(logit)


def dataset(n: int, seed: int = SEED, period: int = 0) -> list[Sample]:
    """n заявок без стоп-факторов: заявки со стоп-факторами отклоняются до скоринга и в обучение не идут."""
    rng = random.Random(f"{seed}-{period}")
    rows: list[Sample] = []
    while len(rows) < n:
        sources, form, pd = company(rng, period)
        features = build_features(sources, form, AS_OF)
        defaulted = rng.random() < pd
        if stop_factors(features):
            continue
        rows.append(Sample(features, LoanRequest.from_form(form), defaulted, pd))
    return rows


# --- Демо-компании для моков ---------------------------------------------------------------

NAMES = [
    "Альтаир",
    "Берёзка",
    "Вектор",
    "Гранит",
    "Дельта",
    "Ермак",
    "Заря",
    "Импульс",
    "Каскад",
    "Лотос",
    "Меридиан",
    "Нева",
    "Орион",
    "Полюс",
    "Рассвет",
    "Сапфир",
    "Тайга",
    "Ундина",
    "Факел",
    "Хорда",
    "Цитадель",
    "Чайка",
    "Шторм",
    "Эдельвейс",
    "Юпитер",
    "Янтарь",
    "Байкал",
    "Волга",
    "Изумруд",
    "Кедр",
    "Маяк",
    "Пегас",
]
SURNAMES = ["Иванов", "Смирнов", "Кузнецов", "Попов", "Соколов", "Лебедев", "Новиков", "Морозов"]
NAMES_M = ["Алексей", "Дмитрий", "Сергей", "Андрей", "Максим", "Илья", "Павел", "Роман"]
PATRONYMICS = ["Иванович", "Петрович", "Сергеевич", "Андреевич", "Олегович", "Викторович"]


def demo_companies(n: int = 32, seed: int = SEED) -> list[dict[str, Any]]:
    """Вымышленные компании для моков: те же блоки, что у персон в data/personas.yaml."""
    from risk.api import decide, score  # здесь, чтобы не было цикла при импорте

    rng = random.Random(f"{seed}-companies")
    companies: list[dict[str, Any]] = []
    used: set[str] = set()
    for i in range(n):
        sources, form, _ = company(rng)
        ie = sources["egrul"]["type"] == "IE"
        inn = inn_ie(rng) if ie else inn_llc(rng)
        while inn in used:
            inn = inn_ie(rng) if ie else inn_llc(rng)
        used.add(inn)
        director = f"{rng.choice(SURNAMES)} {rng.choice(NAMES_M)} {rng.choice(PATRONYMICS)}"
        reg_year = int(sources["egrul"]["registration_date"][:4])
        egrul = {
            "type": sources["egrul"]["type"],
            "name": f"ИП {director}" if ie else f"ООО «{NAMES[i % len(NAMES)]}»",
            ("ogrnip" if ie else "ogrn"): ogrn(rng, reg_year, ie),
            **({} if ie else {"kpp": inn[:4] + "01001"}),
            **sources["egrul"],
            "director": director,
            "address": f"г. Москва, ул. Синтетическая, д. {i + 1}",
        }
        features = build_features(sources, form, AS_OF)
        request = LoanRequest.from_form(form)
        result = score(features, request)
        decision = decide(features, request, result)
        companies.append(
            {
                "id": f"synth-{i + 1:02d}",
                "inn": inn,
                "egrul": egrul,
                **{k: v for k, v in sources.items() if k != "egrul"},
                "application": {
                    "product": form["product_code"],
                    "amount": form["amount_rub"],
                    "term_months": form["term_months"],
                    "declared_monthly_revenue": form["declared_monthly_revenue_rub"],
                    **(
                        {"collateral": {"type": "REAL_ESTATE", "value": form["collateral"]["value_rub"]}}
                        if form["collateral"]
                        else {}
                    ),
                },
                "expected": {
                    "score": result.score,
                    "rating": result.grade,
                    "decision": str(decision.outcome),
                    "reason_codes": decision.reason_codes,
                },
            }
        )
    return companies


def write_companies(path: Path) -> None:
    import yaml

    header = (
        "# Синтетические демо-компании для моков. Сгенерировано: python -m risk.synth companies\n"
        "# Не править руками — перезапишется. Все компании и люди вымышленные, ИНН и ОГРН\n"
        "# случайные с верными контрольными суммами. Ожидаемый исход посчитан по scorecard v1.\n\n"
    )
    body = yaml.safe_dump(
        {"version": 1, "companies": demo_companies()},
        allow_unicode=True,
        sort_keys=False,
        width=110,
        default_flow_style=None,
    )
    path.write_text(header + body, encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["companies"]:
        out = Path(__file__).resolve().parents[1] / "data" / "companies.yaml"
        write_companies(out)
        print(f"Записано: {out}")
    else:
        print(__doc__)
