from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect

from app.models import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]


def run(engine: Engine, fn, *args) -> None:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["configure_logger"] = False
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        fn(config, *args)


@pytest.fixture
def engine(tmp_path: Path) -> Engine:
    return create_engine(f"sqlite:///{tmp_path / 'test.db'}")


def test_upgrade_creates_tables(engine: Engine) -> None:
    run(engine, command.upgrade, "head")
    assert {"products", "users", "alembic_version"} <= set(inspect(engine).get_table_names())


def test_migrations_match_models(engine: Engine) -> None:
    """Модели и миграции не разъехались: autogenerate не находит разницы."""
    run(engine, command.upgrade, "head")
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def test_downgrade_to_base(engine: Engine) -> None:
    run(engine, command.upgrade, "head")
    run(engine, command.downgrade, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
