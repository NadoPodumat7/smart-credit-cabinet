"""Аудит действий.

log() пишет в переданную сессию — то есть в той же транзакции, что и само изменение:
откат изменения откатывает и запись аудита. Своих транзакций не открывает.
"""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.context import get_correlation_id
from app.models import ActorType, AuditLog


def log(
    session: Session,
    *,
    actor_type: ActorType | str,
    actor_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=before,
        after=after,
        correlation_id=correlation_id or get_correlation_id(),
    )
    session.add(entry)
    return entry
