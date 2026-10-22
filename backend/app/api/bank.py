"""Кабинет сотрудника банка."""

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.applications import IdempotencyKey, _command
from app.db import get_session
from app.models import UserRole
from app.schemas import BankInfoRequestCreate, ManualDecisionRequest, ProductCode, VersionedCommand
from app.security import CurrentUser, require_role
from app.services import bank as svc
from app.views import dossier_view, info_request_view

router = APIRouter(prefix="/bank", tags=["bank"])
staff = require_role(UserRole.UNDERWRITER, UserRole.ADMIN)
underwriter = require_role(UserRole.UNDERWRITER)


@router.get("/queue")
def get_queue(
    status_: list[str] | None = Query(default=None, alias="status"),
    product: ProductCode | None = None,
    assignee: Literal["me", "none", "any"] = "any",
    sla: Literal["OK", "WARNING", "BREACHED"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(staff),
) -> dict:
    return svc.queue(
        session,
        user,
        statuses=status_,
        product=product,
        assignee=assignee,
        sla_state=sla,
        limit=limit,
        offset=offset,
    )


@router.get("/applications/{app_id}")
def get_dossier(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(staff)
) -> dict:
    return dossier_view(session, svc.get(session, app_id), user.id)


@router.post("/applications/{app_id}/assign")
def assign(
    app_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(underwriter),
) -> dict:
    app = svc.get(session, app_id)
    svc.assign(session, user, app, body.version)
    session.commit()
    return dossier_view(session, app, user.id)


@router.post("/applications/{app_id}/release")
def release(
    app_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(staff),
) -> dict:
    app = svc.get(session, app_id)
    svc.release(session, user, app, body.version)
    session.commit()
    return dossier_view(session, app, user.id)


@router.post("/applications/{app_id}/decision")
def decide(
    app_id: uuid.UUID,
    body: ManualDecisionRequest,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(underwriter),
    key: str | None = IdempotencyKey,
):
    app = svc.get(session, app_id)

    def action() -> dict:
        svc.decide(session, user, app, body)
        return dossier_view(session, app, user.id)

    return _command(
        session, user, key, f"POST /bank/applications/{app_id}/decision", body.model_dump(), action
    )


@router.post("/applications/{app_id}/info-requests", status_code=status.HTTP_201_CREATED)
def request_info(
    app_id: uuid.UUID,
    body: BankInfoRequestCreate,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(underwriter),
) -> JSONResponse:
    app = svc.get(session, app_id)
    ir = svc.request_info(session, user, app, body)
    session.commit()
    return JSONResponse(info_request_view(ir), status_code=201)
