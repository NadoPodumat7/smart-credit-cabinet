import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "personas.yaml"


@lru_cache
def load() -> dict[str, dict[str, Any]]:
    """Персоны по ИНН из data/personas.yaml."""
    path = Path(os.getenv("PERSONAS_PATH", DEFAULT_PATH))
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {p["inn"]: p for p in raw["personas"]}


def get(inn: str) -> dict[str, Any] | None:
    return load().get(inn)
