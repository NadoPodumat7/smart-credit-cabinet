# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#     "numpy==2.5.4",
#     "pandas==3.1.0",
#     "scikit-learn==1.9.1",
#     "optbinning==1.0.0",
#     "pyyaml==6.0.3",
# ]
# ///
"""Обучение scorecard v2: WoE-биннинг + логистическая регрессия. Владелец — Risk & AI.

Запуск из корня репозитория (uv сам поставит зависимости из шапки файла):
    uv run risk/training/train_scorecard_v2.py

Что делает:
1. Генерирует синтетические заявки (risk/synth.py, фиксированный seed) и делит их 70/30.
2. Для каждого из 10 факторов scorecard v1 подбирает интервалы через optbinning
   с монотонной зависимостью доли дефолтов (чем старше бизнес — тем меньше дефолтов и т.п.).
3. Переводит интервалы в WoE и обучает логистическую регрессию.
4. Переводит коэффициенты в баллы (PDO = 20, 600 баллов при шансах 50:1).
5. Пишет модель в risk/models/scorecard_v2.json, метрики — в risk/models/scorecard_v2_report.json.

В проде модель применяется без этих библиотек: risk/scorecard_v2.py читает JSON.
"""

import json
import math
import random
import sys
from datetime import date
from pathlib import Path

import numpy as np
import yaml
from optbinning import OptimalBinning
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from risk import scorecard  # noqa: E402
from risk.api import LoanRequest, debt_load_for, decide, score  # noqa: E402
from risk.features import build_features  # noqa: E402
from risk.synth import SEED, dataset  # noqa: E402

N_TRAIN_POOL = 20_000
N_NEXT_PERIOD = 10_000
TEST_SHARE = 0.3
PDO, BASE_SCORE, BASE_ODDS = 20, 600, 50
# Рейтинг по вероятности дефолта: верхняя граница PD для A, B, C, D; выше — E.
GRADE_PD_BOUNDS = (("A", 0.015), ("B", 0.04), ("C", 0.10), ("D", 0.25))

# Ожидаемое направление: как доля дефолтов меняется с ростом значения фактора.
TRENDS = {
    "business_age_months": "descending",
    "avg_monthly_turnover_rub": "descending",
    "debt_load": "ascending",
    "tax_debt_rub": "ascending",
    "lawsuits_to_revenue": "ascending",
    "fssp_proceedings": "ascending",
    "bki_inquiries_30d": "ascending",
    "turnover_mismatch": "ascending",
}
CATEGORICAL = {"credit_history", "industry_risk"}
# Код причины ставим, только если интервал заметно хуже среднего, а не на уровне шума.
WOE_REASON_THRESHOLD = -0.1
# Коды причин, когда фактор попал в интервал хуже среднего по портфелю (WoE ниже порога).
REASON_CODES = {
    "business_age_months": "BUSINESS_AGE_SHORT",
    "avg_monthly_turnover_rub": "LOW_TURNOVER",
    "debt_load": "HIGH_DEBT_LOAD",
    "tax_debt_rub": "TAX_DEBT",
    "lawsuits_to_revenue": "LAWSUITS",
    "fssp_proceedings": "FSSP_PROCEEDINGS",
    "bki_inquiries_30d": "MANY_BKI_REQUESTS",
    "turnover_mismatch": "TURNOVER_MISMATCH",
}
CATEGORY_CODES = {
    "credit_history": {
        "none": "NO_CREDIT_HISTORY",
        "overdue_lt30": "BKI_DELINQUENCY_LT30",
        "overdue_30p": "BKI_DELINQUENCY_30P",
    },
    "industry_risk": {"high": "INDUSTRY_RISK_HIGH"},
}


def factor_values(samples) -> dict[str, list]:
    """Значения 10 факторов — теми же функциями, что у scorecard v1."""
    columns = {f.name: [] for f in scorecard.FACTORS}
    for s in samples:
        load = debt_load_for(s.features, s.request)
        for f in scorecard.FACTORS:
            value = f.value(s.features, load)
            columns[f.name].append(str(value) if f.name in CATEGORICAL else float(value))
    return columns


def auc(scores: list[float], defaults: list[bool]) -> float:
    """Вероятность, что у случайного «хорошего» балл выше, чем у случайного дефолтного."""
    by_score: dict[float, list[int]] = {}
    for s, d in zip(scores, defaults, strict=True):
        by_score.setdefault(s, [0, 0])[int(d)] += 1
    goods = sum(not d for d in defaults)
    bads = len(defaults) - goods
    bads_below, total = 0, 0.0
    for s in sorted(by_score):
        good, bad = by_score[s]
        total += good * (bads_below + bad / 2)
        bads_below += bad
    return total / (goods * bads)


def ks(scores: list[float], defaults: list[bool]) -> float:
    """Максимальный разрыв между накопленными долями дефолтных и хороших по баллу."""
    by_score: dict[float, list[int]] = {}
    for s, d in zip(scores, defaults, strict=True):
        by_score.setdefault(s, [0, 0])[int(d)] += 1
    goods = sum(not d for d in defaults)
    bads = len(defaults) - goods
    cum_good = cum_bad = 0
    best = 0.0
    for s in sorted(by_score):
        good, bad = by_score[s]
        cum_good += good
        cum_bad += bad
        best = max(best, abs(cum_bad / bads - cum_good / goods))
    return best


def psi(expected: list[float], actual: list[float], edges: list[float]) -> float:
    def shares(values):
        counts = np.histogram(values, bins=[-math.inf, *edges, math.inf])[0]
        return np.maximum(counts / len(values), 1e-4)

    e, a = shares(expected), shares(actual)
    return float(np.sum((a - e) * np.log(a / e)))


def main() -> None:
    pool = dataset(N_TRAIN_POOL, SEED, period=0)
    order = list(range(len(pool)))
    random.Random(SEED).shuffle(order)
    cut = int(len(pool) * (1 - TEST_SHARE))
    train = [pool[i] for i in order[:cut]]
    test = [pool[i] for i in order[cut:]]
    next_period = dataset(N_NEXT_PERIOD, SEED, period=1)

    x_train = factor_values(train)
    y_train = np.array([s.default for s in train], dtype=int)
    y_test = [s.default for s in test]
    y_next = [s.default for s in next_period]

    factors, woe_train, iv = [], [], {}
    for name in x_train:
        cat = name in CATEGORICAL
        if cat:
            # Категорий мало (3–4), каждой — свой интервал: так у каждой и свой код причины.
            groups = [[c] for c in sorted(set(x_train[name]))]
            index = {c: i for i, g in enumerate(groups) for c in g}
            bin_of = [index[v] for v in x_train[name]]
            n_bins = len(groups)
        else:
            optb = OptimalBinning(
                name=name,
                dtype="numerical",
                monotonic_trend=TRENDS[name],
                max_n_bins=5,
                min_bin_size=0.02,
                solver="cp",
            )
            values = np.array(x_train[name], dtype=float)
            optb.fit(values, y_train)
            splits = [float(s) for s in optb.splits]
            bin_of = list(np.searchsorted(splits, values, side="right"))
            n_bins = len(splits) + 1
        bad_total, good_total = int(y_train.sum()), int(len(y_train) - y_train.sum())
        bins, iv[name] = [], 0.0
        for i in range(n_bins):
            members = [y for b, y in zip(bin_of, y_train, strict=True) if b == i]
            bad = sum(members)
            good = len(members) - bad
            woe = math.log(((good + 0.5) / good_total) / ((bad + 0.5) / bad_total))
            iv[name] += (good / good_total - bad / bad_total) * woe
            bins.append(
                {
                    "count": len(members),
                    "share": round(len(members) / len(y_train), 4),
                    "event_rate": round(bad / len(members), 4) if members else 0.0,
                    "woe": woe,
                }
            )
        factor = {"name": name, "type": "categorical" if cat else "numerical", "bins": bins}
        if cat:
            factor["groups"] = groups
        else:
            factor["splits"] = splits
        factors.append(factor)
        woe_train.append([bins[b]["woe"] for b in bin_of])

    x = np.array(woe_train).T
    lr = LogisticRegression(C=1.0, max_iter=1000)
    lr.fit(x, y_train)
    beta0, betas = float(lr.intercept_[0]), [float(b) for b in lr.coef_[0]]

    scale = PDO / math.log(2)
    offset = BASE_SCORE - scale * math.log(BASE_ODDS)
    n = len(factors)
    for f, beta in zip(factors, betas, strict=True):
        f["beta"] = round(beta, 6)
        for b in f["bins"]:
            b["points"] = round(-scale * beta * b["woe"] + (offset - scale * beta0) / n)
        best = max(b["points"] for b in f["bins"])
        for i, b in enumerate(f["bins"]):
            code = None
            if b["woe"] < WOE_REASON_THRESHOLD and b["points"] < best:
                if f["type"] == "categorical":
                    codes = {CATEGORY_CODES[f["name"]].get(c) for c in f["groups"][i]} - {None}
                    code = sorted(codes)[0] if codes else None
                else:
                    code = REASON_CODES[f["name"]]
            b["reason_code"] = code
            b["woe"] = round(b["woe"], 4)

    def pd_of(total: float) -> float:
        return 1 / (1 + math.exp((total - offset) / scale))

    # Граница рейтинга в баллах: минимальный балл, при котором PD не выше границы.
    cutoffs = []
    for grade, bound in GRADE_PD_BOUNDS:
        cutoffs.append([grade, math.ceil(offset + scale * math.log((1 - bound) / bound))])

    model = {
        "model_version": "scorecard-v2",
        "training": {
            "seed": SEED,
            "train_size": len(train),
            "test_size": len(test),
            "default_rate_train": round(float(y_train.mean()), 4),
            "method": "optbinning OptimalBinning (монотонные интервалы) → WoE → LogisticRegression",
        },
        "scale": {
            "pdo": PDO,
            "base_score": BASE_SCORE,
            "base_odds": BASE_ODDS,
            "offset": offset,
            "factor": scale,
        },
        "intercept": round(beta0, 6),
        "grade_cutoffs": cutoffs,
        "factors": factors,
    }
    models = ROOT / "risk" / "models"
    models.mkdir(exist_ok=True)
    (models / "scorecard_v2.json").write_text(json.dumps(model, ensure_ascii=False, indent=1) + "\n")

    # --- Проверка: те же функции, что в проде ---------------------------------------------
    from risk import scorecard_v2

    scorecard_v2.load.cache_clear()

    def run(samples, model_name):
        return [score(s.features, s.request, model=model_name) for s in samples]

    report = {"metrics": {}, "calibration": {}, "psi": {}, "iv": {k: round(v, 3) for k, v in iv.items()}}
    for model_name in ("scorecard-v1", "scorecard-v2"):
        res_test = run(test, model_name)
        scores = [r.score for r in res_test]
        report["metrics"][model_name] = {
            "gini_test": round(2 * auc(scores, y_test) - 1, 3),
            "ks_test": round(ks(scores, y_test), 3),
            "gini_train": round(
                2 * auc([r.score for r in run(train, model_name)], [s.default for s in train]) - 1, 3
            ),
            "gini_next_period": round(
                2 * auc([r.score for r in run(next_period, model_name)], y_next) - 1, 3
            ),
        }
        table = []
        for grade in "ABCDE":
            idx = [i for i, r in enumerate(res_test) if r.grade == grade]
            if idx:
                table.append(
                    {
                        "grade": grade,
                        "count": len(idx),
                        "share": round(len(idx) / len(res_test), 3),
                        "pd_model": round(sum(res_test[i].pd for i in idx) / len(idx), 4),
                        "default_rate": round(sum(y_test[i] for i in idx) / len(idx), 4),
                    }
                )
        report["calibration"][model_name] = table
        base = [r.score for r in run(train, model_name)]
        edges = sorted(set(np.quantile(base, [i / 10 for i in range(1, 10)]).tolist()))
        report["psi"][model_name] = {
            "test_vs_train": round(psi(base, scores, edges), 4),
            "next_period_vs_train": round(
                psi(base, [r.score for r in run(next_period, model_name)], edges), 4
            ),
        }

    report["default_rate"] = {
        "train": round(float(y_train.mean()), 4),
        "test": round(sum(y_test) / len(y_test), 4),
        "next_period": round(sum(y_next) / len(y_next), 4),
    }
    report["lr"] = {"intercept": round(beta0, 4), "betas": {f["name"]: round(f["beta"], 4) for f in factors}}
    report["monotonic"] = {
        f["name"]: (
            "categorical"
            if f["type"] == "categorical"
            else all(
                (a["event_rate"] <= b["event_rate"]) == (TRENDS[f["name"]] == "ascending")
                for a, b in zip(f["bins"], f["bins"][1:], strict=False)
            )
        )
        for f in factors
    }

    personas = []
    raw = yaml.safe_load((ROOT / "data" / "personas.yaml").read_text(encoding="utf-8"))["personas"]
    for p in raw:
        app = p["application"]
        form = {
            "product_code": app["product"],
            "amount_rub": app["amount"],
            "term_months": app["term_months"],
            "declared_monthly_revenue_rub": app["declared_monthly_revenue"],
            "collateral": {"value_rub": app["collateral"]["value"]} if app.get("collateral") else None,
            "consents": {"bki": {"given": True}},
        }
        features = build_features(p, form, date(2026, 10, 26))
        request = LoanRequest.from_form(form)
        row = {"id": p["id"]}
        for model_name in ("scorecard-v1", "scorecard-v2"):
            r = score(features, request, model=model_name)
            d = decide(features, request, r)
            row[model_name] = {
                "score": r.score,
                "grade": r.grade,
                "pd": round(r.pd, 4),
                "outcome": str(d.outcome),
            }
        personas.append(row)
    report["personas"] = personas

    (models / "scorecard_v2_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
