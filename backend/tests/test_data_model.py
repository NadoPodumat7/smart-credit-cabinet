from app import data_model
from app.models import Base


def test_docs_up_to_date() -> None:
    """docs/data-model.md сгенерирован из текущих моделей. Упал — запусти python -m app.data_model."""
    assert data_model.DOC_PATH.read_text(encoding="utf-8") == data_model.render_markdown()


def test_every_table_described() -> None:
    assert {t.name for t in Base.metadata.sorted_tables} == set(data_model.DESCRIPTIONS)
