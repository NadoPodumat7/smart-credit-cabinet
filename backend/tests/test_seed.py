from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.orm import Session

from app import seed
from app.models import Product, User, UserRole

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def engine(tmp_path: Path) -> Engine:
    """Схема из миграций, а не create_all: сид проверяется на той же схеме, что в compose."""
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["configure_logger"] = False
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    return engine


@pytest.fixture
def personas() -> list[dict]:
    return seed.load_personas(seed.personas_path())


def run_seed(engine: Engine, personas: list[dict]) -> dict[str, int]:
    with Session(engine) as session, session.begin():
        return seed.seed(session, personas)


def count(engine: Engine, model) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(model))


def test_seed_creates_products_and_users(engine: Engine, personas: list[dict]) -> None:
    created = run_seed(engine, personas)

    assert created == {"products": len(seed.PRODUCTS), "users": len(seed.STAFF) + len(personas)}
    assert count(engine, Product) == len(seed.PRODUCTS)
    assert count(engine, User) == len(seed.STAFF) + len(personas)


def test_seed_is_idempotent(engine: Engine, personas: list[dict]) -> None:
    run_seed(engine, personas)
    created = run_seed(engine, personas)

    assert created == {"products": 0, "users": 0}
    assert count(engine, Product) == len(seed.PRODUCTS)
    assert count(engine, User) == len(seed.STAFF) + len(personas)


def test_clients_bound_to_persona_inn(engine: Engine, personas: list[dict]) -> None:
    run_seed(engine, personas)

    with Session(engine) as session:
        clients = session.scalars(select(User).where(User.role == UserRole.CLIENT)).all()
    assert {(u.login, u.org_inn) for u in clients} == {(p["login"], p["inn"]) for p in personas}


def test_reseed_updates_existing_rows(engine: Engine, personas: list[dict]) -> None:
    run_seed(engine, personas)
    with Session(engine) as session, session.begin():
        product = session.scalars(select(Product).where(Product.code == "EXPRESS")).one()
        product.name = "устаревшее имя"

    run_seed(engine, personas)

    with Session(engine) as session:
        product = session.scalars(select(Product).where(Product.code == "EXPRESS")).one()
    assert product.name == next(p["name"] for p in seed.PRODUCTS if p["code"] == "EXPRESS")


def test_personas_path_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "personas.yaml"
    monkeypatch.setenv("PERSONAS_PATH", str(path))
    assert seed.personas_path() == path
