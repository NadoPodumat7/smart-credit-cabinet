from collections.abc import Callable, Iterator

from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_session_factory() -> Callable[[], Session]:
    """Фабрика сессий; тесты подменяют её одной зависимостью."""
    return SessionLocal


def get_session(factory: Callable[[], Session] = Depends(get_session_factory)) -> Iterator[Session]:
    """Сессия на запрос. Коммитит обработчик; необработанная ошибка — откат при закрытии."""
    with factory() as session:
        yield session


def ping() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
