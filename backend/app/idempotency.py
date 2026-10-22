"""Idempotency-Key для команд (практика Stripe, черновик IETF).

Повтор с тем же ключом и телом — исходный ответ без повторного выполнения;
с тем же ключом и другим телом — 422 IDEMPOTENCY_KEY_REUSED.
Ответ запоминается в той же транзакции, что и сама команда.
"""

import hashlib
import json
from typing import Any

from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import IdempotencyRecord
from app.security import CurrentUser


def _hash(endpoint: str, body: Any) -> str:
    raw = json.dumps({"endpoint": endpoint, "body": body}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def replay(
    session: Session, user: CurrentUser, key: str | None, endpoint: str, body: Any
) -> JSONResponse | None:
    if not key:
        return None
    record = session.scalars(
        select(IdempotencyRecord).where(IdempotencyRecord.user_id == user.id, IdempotencyRecord.key == key)
    ).first()
    if record is None:
        return None
    if record.request_hash != _hash(endpoint, body):
        raise ApiError(422, "IDEMPOTENCY_KEY_REUSED", "Ключ уже использован для другого запроса")
    return JSONResponse(
        record.response_body, status_code=record.response_status, headers={"Idempotent-Replay": "true"}
    )


def remember(
    session: Session, user: CurrentUser, key: str | None, endpoint: str, body: Any, status: int, response: Any
) -> None:
    if not key:
        return
    session.add(
        IdempotencyRecord(
            user_id=user.id,
            key=key[:64],
            endpoint=endpoint,
            request_hash=_hash(endpoint, body),
            response_status=status,
            response_body=json.loads(json.dumps(response, default=str)),
        )
    )
