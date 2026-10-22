"""SSE: статус заявки обновляется в обоих кабинетах без перезагрузки.

Источник — status_history (id строки = SSE id = Last-Event-ID), а не outbox: outbox
вычитывает воркер, а история доступна любой реплике API, без Redis.
EventSource в браузере не умеет заголовки, поэтому токен можно передать в ?access_token=.
"""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select

from app.config import settings
from app.db import get_session_factory
from app.errors import ApiError
from app.models import StatusHistory, UserRole
from app.security import CurrentUser, current_user
from app.services.applications import get_for_user

router = APIRouter(tags=["events"])
POLL_SECONDS = 1.0
HEARTBEAT_SECONDS = 15.0


def _user(request: Request, access_token: str | None) -> CurrentUser:
    header = request.headers.get("authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else access_token
    if not token:
        raise ApiError(401, "UNAUTHORIZED", "Нет токена")
    return current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


def _new_rows(session_factory, app_id: uuid.UUID, after: int) -> list[dict]:
    with session_factory() as session:
        rows = session.scalars(
            select(StatusHistory)
            .where(StatusHistory.application_id == app_id, StatusHistory.id > after)
            .order_by(StatusHistory.id)
        )
        return [
            {
                "id": r.id,
                "application_id": str(r.application_id),
                "from": r.from_status,
                "to": r.to_status,
                "reason": r.reason,
                "correlation_id": r.correlation_id,
                "occurred_at": r.occurred_at.isoformat(),
            }
            for r in rows
        ]


@router.get("/applications/{app_id}/events")
async def stream_events(
    app_id: uuid.UUID,
    request: Request,
    access_token: str | None = Query(default=None),
    last_event_id: int | None = Query(default=None),
    session_factory=Depends(get_session_factory),
) -> StreamingResponse:
    user = _user(request, access_token)
    if user.role not in (UserRole.CLIENT, UserRole.UNDERWRITER, UserRole.ADMIN):
        raise ApiError(403, "FORBIDDEN")
    with session_factory() as session:
        get_for_user(session, user, app_id)  # 404 для чужой заявки
    after = int(request.headers.get("last-event-id") or last_event_id or 0)

    async def events() -> AsyncIterator[str]:
        nonlocal after
        loop = asyncio.get_running_loop()
        deadline = loop.time() + settings.sse_max_seconds
        last_sent = loop.time()
        yield "retry: 3000\n\n"
        while loop.time() < deadline and not await request.is_disconnected():
            for row in await run_in_threadpool(_new_rows, session_factory, app_id, after):
                after = row["id"]
                last_sent = loop.time()
                yield f"id: {row['id']}\nevent: application.status_changed\ndata: {json.dumps(row)}\n\n"
            if loop.time() - last_sent > HEARTBEAT_SECONDS:
                last_sent = loop.time()
                yield ": ping\n\n"
            await asyncio.sleep(POLL_SECONDS)

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(events(), media_type="text/event-stream", headers=headers)
