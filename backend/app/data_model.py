"""ER-диаграмма docs/data-model.md из ORM-моделей: python -m app.data_model.

Как и диаграмма состояний, генерируется из кода — test_data_model падает, если файл устарел.
"""

import sys
from pathlib import Path

from sqlalchemy import Table

from app.models import Base

DOC_PATH = Path(__file__).resolve().parents[2] / "docs" / "data-model.md"

DESCRIPTIONS = {
    "users": "Учётки: клиенты (руководитель, бухгалтер), андеррайтеры, админы",
    "products": "Каталог продуктов (risk/products.py)",
    "applications": "Заявка: анкета, статус, версия, таймер",
    "status_history": "Журнал переходов state machine",
    "audit_log": "Аудит действий, пишется в транзакции изменения",
    "outbox_event": "Transactional outbox для воркера",
    "external_checks": "Ответы внешних источников по заявке",
    "score_results": "Скоринг: балл, рейтинг, PD, снапшот признаков",
    "decisions": "Решения AUTO/MANUAL и рекомендация движка",
    "offers": "Предложения: одобрение и контрпредложения",
    "info_requests": "Дозапросы конвейера и андеррайтера",
    "documents": "Загруженные документы",
    "contracts": "Договор и хэш кода подписания",
    "disbursements": "Выдача через АБС",
    "idempotency_records": "Ответы на команды с Idempotency-Key",
    "policies": "Версии кредитной политики: пороги и ставки (админка)",
}


def _type(column) -> str:
    name = type(column.type).__name__
    return {"JSON": "jsonb", "BigInteger": "bigint", "LargeBinary": "bytes"}.get(name, name.lower())


def _table(table: Table) -> list[str]:
    lines = [f"  {table.name} {{"]
    # UK — только одноколоночные: составной ключ (user_id, key) не делает user_id уникальным.
    unique = {
        c.columns[0].name
        for c in table.constraints
        if c.__class__.__name__ == "UniqueConstraint" and len(c.columns) == 1
    }
    for column in table.columns:
        keys = []
        if column.primary_key:
            keys.append("PK")
        if column.foreign_keys:
            keys.append("FK")
        if column.unique or column.name in unique:
            keys.append("UK")
        lines.append(f"    {_type(column)} {column.name}{' ' + ','.join(keys) if keys else ''}")
    lines.append("  }")
    return lines


def render_markdown() -> str:
    tables = Base.metadata.sorted_tables
    lines = [
        "# Модель данных",
        "",
        "<!-- Файл сгенерирован: cd backend && uv run python -m app.data_model. Руками не править. -->",
        "",
        "Источник правды — ORM-модели [`backend/app/models.py`](../backend/app/models.py) и миграции Alembic",
        "в `backend/migrations/versions` (тест сверяет их между собой).",
        "PostgreSQL 16, JSONB для гибких полей.",
        "",
        "```mermaid",
        "erDiagram",
    ]
    for table in tables:
        for fk in sorted(table.foreign_keys, key=lambda f: f.parent.name):
            lines.append(f"  {fk.column.table.name} ||--o{{ {table.name} : {fk.parent.name}")
    for table in tables:
        lines += _table(table)
    lines += ["```", "", "## Таблицы", "", "| Таблица | Что хранит |", "|---|---|"]
    lines += [f"| `{t.name}` | {DESCRIPTIONS.get(t.name, '')} |" for t in tables]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    DOC_PATH.write_text(render_markdown(), encoding="utf-8", newline="\n")
    print(f"written {DOC_PATH}", file=sys.stderr)
