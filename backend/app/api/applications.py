"""Кабинет клиента: заявка, дозапрос, документы, оферта, договор, история."""

import uuid
from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Header, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import idempotency
from app.db import get_session
from app.models import Document, StatusHistory, UserRole
from app.schemas import ApplicationForm, ApplicationPatch, InfoRequestResponse, SignRequest, VersionedCommand
from app.security import CurrentUser, require_role
from app.services import applications as svc
from app.views import (
    application_view,
    contract_view,
    document_view,
    history_view,
    info_request_view,
    iso,
    latest_decision,
    offer_view,
    offers_of,
)

router = APIRouter(tags=["applications"])
client = require_role(UserRole.CLIENT)
client_or_bank = require_role(UserRole.CLIENT, UserRole.UNDERWRITER, UserRole.ADMIN)
IdempotencyKey = Header(default=None, alias="Idempotency-Key", max_length=64)
# Поля ApplicationSummary для списка «Мои заявки».
SUMMARY_FIELDS = (
    "id",
    "number",
    "status",
    "version",
    "product_code",
    "amount_rub",
    "term_months",
    "created_at",
    "updated_at",
)


def _command(
    session: Session,
    user: CurrentUser,
    key: str | None,
    endpoint: str,
    body: dict,
    action: Callable[[], dict],
    *,
    status_code: int = 200,
) -> JSONResponse | dict:
    """Команда с Idempotency-Key: повтор возвращает сохранённый ответ, команда не выполняется дважды."""
    replayed = idempotency.replay(session, user, key, endpoint, body)
    if replayed is not None:
        return replayed
    result = action()
    idempotency.remember(session, user, key, endpoint, body, status_code, result)
    session.commit()
    return JSONResponse(result, status_code=status_code) if status_code != 200 else result


@router.get("/applications")
def list_applications(
    session: Session = Depends(get_session), user: CurrentUser = Depends(client)
) -> list[dict]:
    views = [application_view(session, app, user.org_role) for app in svc.list_for_org(session, user.org_inn)]
    return [{k: v[k] for k in SUMMARY_FIELDS if k in v} for v in views]


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def create_application(
    body: ApplicationForm,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
    key: str | None = IdempotencyKey,
):
    def action() -> dict:
        app = svc.create(session, user, body)
        session.flush()
        return application_view(session, app, user.org_role)

    return _command(
        session, user, key, "POST /applications", body.model_dump(mode="json"), action, status_code=201
    )


@router.get("/applications/{app_id}")
def get_application(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client)
) -> dict:
    return application_view(session, svc.get_for_user(session, user, app_id), user.org_role)


@router.patch("/applications/{app_id}")
def update_application(
    app_id: uuid.UUID,
    body: ApplicationPatch,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    form = ApplicationForm.model_validate(body.model_dump(exclude_unset=True, exclude={"version"}))
    svc.update_draft(session, user, app, form, body.version)
    session.commit()
    return application_view(session, app, user.org_role)


@router.post("/applications/{app_id}/submit")
def submit_application(
    app_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
    key: str | None = IdempotencyKey,
):
    app = svc.get_for_user(session, user, app_id)

    def action() -> dict:
        svc.submit(session, user, app, body.version)
        return application_view(session, app, user.org_role)

    return _command(session, user, key, f"POST /applications/{app_id}/submit", body.model_dump(), action)


@router.post("/applications/{app_id}/cancel")
def cancel_application(
    app_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    svc.cancel(session, user, app, body.version)
    session.commit()
    return application_view(session, app, user.org_role)


@router.get("/applications/{app_id}/history")
def get_history(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client_or_bank)
) -> list[dict]:
    app = svc.get_for_user(session, user, app_id)
    rows = session.scalars(
        select(StatusHistory).where(StatusHistory.application_id == app.id).order_by(StatusHistory.id)
    )
    return [history_view(r) for r in rows]


# --- Дозапрос и документы ---------------------------------------------------------------------


@router.get("/applications/{app_id}/info-requests", tags=["info-requests"])
def list_info_requests(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client_or_bank)
) -> list[dict]:
    app = svc.get_for_user(session, user, app_id)
    return [info_request_view(ir) for ir in svc.list_info_requests(session, app)]


@router.post("/applications/{app_id}/info-requests/{request_id}/response", tags=["info-requests"])
def answer_info_request(
    app_id: uuid.UUID,
    request_id: uuid.UUID,
    body: InfoRequestResponse,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    svc.answer_info_request(session, user, app, request_id, body)
    session.commit()
    return application_view(session, app, user.org_role)


@router.get("/applications/{app_id}/documents", tags=["documents"])
def list_documents(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client_or_bank)
) -> list[dict]:
    app = svc.get_for_user(session, user, app_id)
    docs = session.scalars(
        select(Document).where(Document.application_id == app.id).order_by(Document.uploaded_at)
    )
    return [document_view(d) for d in docs]


@router.post("/applications/{app_id}/documents", tags=["documents"], status_code=status.HTTP_201_CREATED)
async def upload_document(
    app_id: uuid.UUID,
    file: UploadFile = File(...),
    kind: Literal["BANK_STATEMENT", "FINANCIAL_REPORT", "COLLATERAL_DOC", "OTHER"] = Form(...),
    info_request_id: uuid.UUID | None = Form(default=None),
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    content = await file.read(svc.MAX_DOCUMENT_BYTES + 1)
    doc = svc.add_document(
        session,
        user,
        app,
        kind=kind,
        filename=file.filename or "document",
        content_type=file.content_type or "application/octet-stream",
        content=content,
        info_request_id=info_request_id,
    )
    session.commit()
    return document_view(doc)


# --- Оферта и договор ------------------------------------------------------------------------


@router.get("/applications/{app_id}/offers", tags=["offers"])
def list_offers(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client_or_bank)
) -> list[dict]:
    app = svc.get_for_user(session, user, app_id)
    decision = latest_decision(session, app.id)
    return [offer_view(o) for o in offers_of(session, decision.id)] if decision else []


@router.post("/applications/{app_id}/offers/{offer_id}/accept", tags=["offers"])
def accept_offer(
    app_id: uuid.UUID,
    offer_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
    key: str | None = IdempotencyKey,
):
    app = svc.get_for_user(session, user, app_id)

    def action() -> dict:
        svc.accept_offer(session, user, app, offer_id, body.version)
        return application_view(session, app, user.org_role)

    endpoint = f"POST /applications/{app_id}/offers/{offer_id}/accept"
    return _command(session, user, key, endpoint, body.model_dump(), action)


@router.post("/applications/{app_id}/offers/decline", tags=["offers"])
def decline_offers(
    app_id: uuid.UUID,
    body: VersionedCommand,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    svc.decline_offers(session, user, app, body.version)
    session.commit()
    return application_view(session, app, user.org_role)


@router.get("/applications/{app_id}/contract", tags=["contract"])
def get_contract(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client_or_bank)
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    return contract_view(session, svc.get_contract(session, app))


@router.post("/applications/{app_id}/contract/code", tags=["contract"])
def issue_signing_code(
    app_id: uuid.UUID, session: Session = Depends(get_session), user: CurrentUser = Depends(client)
) -> dict:
    app = svc.get_for_user(session, user, app_id)
    code, expires_at = svc.issue_signing_code(session, user, app)
    session.commit()
    return {"code": code, "expires_at": iso(expires_at)}


@router.post("/applications/{app_id}/contract/sign", tags=["contract"])
def sign_contract(
    app_id: uuid.UUID,
    body: SignRequest,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(client),
    key: str | None = IdempotencyKey,
):
    app = svc.get_for_user(session, user, app_id)

    def action() -> dict:
        svc.sign(session, user, app, body)
        return application_view(session, app, user.org_role)

    return _command(
        session, user, key, f"POST /applications/{app_id}/contract/sign", body.model_dump(), action
    )
