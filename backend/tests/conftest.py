import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
# Задан — тесты с БД идут на этом Postgres (схема пересоздаётся на каждый тест), иначе — на SQLite.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


def _upgrade(engine: Engine) -> None:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["configure_logger"] = False
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


@pytest.fixture
def migrated_engine(tmp_path: Path) -> Engine:
    """Схема из миграций, а не create_all: тесты идут на той же схеме, что в compose."""
    if TEST_DATABASE_URL:
        engine = create_engine(TEST_DATABASE_URL)
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    else:
        # check_same_thread=False: TestClient выполняет синхронные обработчики в пуле потоков.
        engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    _upgrade(engine)
    yield engine
    engine.dispose()
