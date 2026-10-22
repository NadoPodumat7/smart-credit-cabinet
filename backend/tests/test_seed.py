from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app import seed
from app.models import OrgRole, Product, User, UserRole


@pytest.fixture
def engine(migrated_engine: Engine) -> Engine:
    return migrated_engine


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

    users = len(seed.STAFF) + 2 * len(personas)  # руководитель и бухгалтер на персону
    assert created == {"products": len(seed.PRODUCTS), "users": users, "policies": 1}
    assert count(engine, Product) == len(seed.PRODUCTS)
    assert count(engine, User) == users


def test_seed_is_idempotent(engine: Engine, personas: list[dict]) -> None:
    run_seed(engine, personas)
    created = run_seed(engine, personas)

    assert created == {"products": 0, "users": 0, "policies": 0}
    assert count(engine, Product) == len(seed.PRODUCTS)
    assert count(engine, User) == len(seed.STAFF) + 2 * len(personas)


def test_clients_bound_to_persona_inn(engine: Engine, personas: list[dict]) -> None:
    run_seed(engine, personas)

    with Session(engine) as session:
        clients = session.scalars(select(User).where(User.role == UserRole.CLIENT)).all()
    owners = {(u.login, u.org_inn) for u in clients if u.org_role == OrgRole.OWNER}
    accountants = {(u.login, u.org_inn) for u in clients if u.org_role == OrgRole.ACCOUNTANT}
    assert owners == {(p["login"], p["inn"]) for p in personas}
    assert accountants == {(p["login"].replace("client.", "accountant."), p["inn"]) for p in personas}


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
