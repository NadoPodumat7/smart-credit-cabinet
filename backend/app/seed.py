"""Демо-данные: продукты и учётки.

Продукты — из risk/products.py (единый источник), учётки — из data/personas.yaml.
Запуск: python -m app.seed (в Docker — сервис migrate после миграций и make seed).
Идемпотентно: upsert по естественному ключу (код продукта, логин), повторный запуск
обновляет записи и не создаёт дублей. Учётки клиентов строятся по data/personas.yaml,
ИНН в коде не хранятся.
"""

import logging
import os
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Base, Product, User, UserRole
from app.security import hash_password, verify_password
from risk.products import PRODUCTS

log = logging.getLogger("seed")

DEFAULT_PERSONAS_PATH = Path(__file__).resolve().parents[2] / "data" / "personas.yaml"

STAFF: list[dict[str, Any]] = [
    {"login": "underwriter", "full_name": "Андеррайтер Демо", "role": UserRole.UNDERWRITER},
    {"login": "admin", "full_name": "Администратор Демо", "role": UserRole.ADMIN},
]


def personas_path() -> Path:
    return Path(os.getenv("PERSONAS_PATH", str(DEFAULT_PERSONAS_PATH)))


def load_personas(path: Path) -> list[dict[str, Any]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return raw["personas"]


def client_users(personas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Один клиент-владелец на каждую персону: логин из персоны, организация по ИНН персоны."""
    return [
        {
            "login": p.get("login") or f"client.{p['id']}",
            "full_name": p["egrul"].get("director") or p["egrul"]["name"],
            "role": UserRole.CLIENT,
            "org_inn": p["inn"],
        }
        for p in personas
    ]


def upsert[M: Base](session: Session, model: type[M], key: str, values: dict[str, Any]) -> tuple[M, bool]:
    """Создаёт или обновляет запись по естественному ключу. Возвращает (запись, новая ли)."""
    column = getattr(model, key)
    obj = session.scalars(select(model).where(column == values[key])).one_or_none()
    if obj is None:
        obj = model(**values)
        session.add(obj)
        return obj, True
    for field, value in values.items():
        setattr(obj, field, value)
    return obj, False


def seed(session: Session, personas: list[dict[str, Any]], demo_password: str = "demo") -> dict[str, int]:  # noqa: S107
    """Заливает продукты и учётки, возвращает число созданных записей по таблицам."""
    created = {"products": 0, "users": 0}
    for product in PRODUCTS:
        created["products"] += upsert(session, Product, "code", product)[1]
    for values in STAFF + client_users(personas):
        user, is_new = upsert(session, User, "login", {"org_inn": None, **values})
        created["users"] += is_new
        # Хэш с солью меняется при каждом вычислении — перехэшируем, только если пароль сменили.
        if not verify_password(demo_password, user.password_hash):
            user.password_hash = hash_password(demo_password)
    session.flush()
    return created


def main() -> None:
    from app.config import settings
    from app.db import engine

    logging.basicConfig(level=settings.log_level)
    path = personas_path()
    personas = load_personas(path)
    with Session(engine) as session, session.begin():
        created = seed(session, personas, settings.demo_password)
    log.info(
        "seed done: personas from %s, products %d (new %d), users %d (new %d)",
        path,
        len(PRODUCTS),
        created["products"],
        len(STAFF) + len(personas),
        created["users"],
    )


if __name__ == "__main__":
    main()
