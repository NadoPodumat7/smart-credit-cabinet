"""Scorecard v2: логистическая регрессия на WoE, обученная на синтетике. Владелец — Risk & AI.

Модель лежит в risk/models/scorecard_v2.json, обучает её risk/training/train_scorecard_v2.py.
Здесь только применение: найти интервал каждого фактора, сложить баллы, перевести балл в PD.
Значения факторов берутся теми же функциями, что у v1, поэтому обе версии видят одно и то же.
"""

import json
import math
from bisect import bisect_right
from functools import cache
from pathlib import Path
from typing import Any

from risk.features import Features
from risk.scorecard import FACTORS, FactorPoints, _display

MODEL_PATH = Path(__file__).resolve().parent / "models" / "scorecard_v2.json"


@cache
def load(path: Path = MODEL_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def model_version() -> str:
    return load()["model_version"]


def _bin_index(factor: dict[str, Any], value: float | str) -> int:
    if factor["type"] == "categorical":
        for i, group in enumerate(factor["groups"]):
            if str(value) in group:
                return i
        raise ValueError(f"Категория {value!r} фактора {factor['name']} не встречалась при обучении")
    return bisect_right(factor["splits"], value)


def score_factors(features: Features, debt_load: float) -> list[FactorPoints]:
    model = {f["name"]: f for f in load()["factors"]}
    result = []
    for factor in FACTORS:
        value = factor.value(features, debt_load)
        trained = model[factor.name]
        b = trained["bins"][_bin_index(trained, value)]
        best = max(x["points"] for x in trained["bins"])
        result.append(FactorPoints(factor.name, _display(value), b["points"], best, b["reason_code"]))
    return result


def pd_for(total: int) -> float:
    scale = load()["scale"]
    return 1 / (1 + math.exp((total - scale["offset"]) / scale["factor"]))


def grade_for(total: int) -> str:
    for grade, cutoff in load()["grade_cutoffs"]:
        if total >= cutoff:
            return grade
    return "E"
