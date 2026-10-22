"""Заявка со стороны клиента: черновик, подача, отмена, дозапрос, документы, оферта, подписание."""

import hashlib
import secrets
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app import audit
from app import state_machine as sm
from app.config import settings
from app.errors import ApiError, field_error, not_found, validation
from app.models import (
    Application,
    Contract,
    Document,
    InfoRequest,
    Offer,
    Product,
    UserRole,
    as_utc,
    utcnow,
)
from app.models import ApplicationStatus as S
from app.schemas import ApplicationForm, InfoRequestResponse, SignRequest
from app.security import CurrentUser, hash_password, require_org_action, verify_password

MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"application/pdf", "image/jpeg", "image/png"}
SIGNING_CODE_TTL_MINUTES = 10


# --- Чтение с проверкой доступа -------------------------------------------------------------


def get_for_user(session: Session, user: CurrentUser, app_id: uuid.UUID) -> Application:
    """Клиент видит только заявки своей организации: чужая для него не существует (404, BOLA)."""
    app = session.get(Application, app_id)
    if app is None or (user.role == UserRole.CLIENT and app.org_inn != user.org_inn):
        raise not_found("Заявка")
    return app


def list_for_org(session: Session, org_inn: str) -> list[Application]:
    return list(
        session.scalars(
            select(Application).where(Application.org_inn == org_inn).order_by(Application.created_at.desc())
        )
    )


# --- Черновик ----------------------------------------------------------------------------------


def next_number(session: Session, prefix: str = "CR") -> str:
    """CR-2026-000123: sequence в Postgres, max + 1 в SQLite тестов."""
    if session.get_bind().dialect.name == "postgresql":
        n = session.scalar(text("SELECT nextval('application_number_seq')"))
    else:
        n = (session.scalar(select(func.count()).select_from(Application)) or 0) + 1
    return f"{prefix}-{utcnow().year}-{n:06d}"


def _check_version(app: Application, version: int) -> None:
    if app.version != version:
        raise sm.VersionConflict(f"Ожидалась версия {version}, текущая {app.version}")


def _flush(session: Session) -> None:
    try:
        session.flush()
    except StaleDataError as exc:
        raise sm.VersionConflict("Заявку изменили параллельно, обновите её") from exc


def _apply_form(session: Session, app: Application, form: ApplicationForm) -> dict[str, Any]:
    """Переносит заданные поля анкеты в заявку. Возвращает изменения для аудита."""
    changed: dict[str, Any] = {}
    data = form.model_dump(exclude_unset=True, exclude={"version"})
    if data.get("product_code"):
        product = session.scalars(select(Product).where(Product.code == data["product_code"])).first()
        if product is None or not product.is_active:
            raise validation([field_error("product_code", "PRODUCT_UNAVAILABLE")])
    consents = data.pop("consents", None)
    for name, value in data.items():
        if getattr(app, name) != value:
            setattr(app, name, value)
            changed[name] = value
    if consents:
        merged = dict(app.consents or {})
        for kind, consent in consents.items():
            if consent is None:
                continue
            current = merged.get(kind) or {}
            if consent["given"] and not current.get("given"):
                # Время и id согласия ставит сервер: это юридический факт, а не ввод клиента.
                merged[kind] = {
                    "given": True,
                    "given_at": utcnow().isoformat(),
                    "consent_id": uuid.uuid4().hex,
                }
            elif not consent["given"]:
                merged[kind] = {"given": False}
        if merged != app.consents:
            app.consents = merged
            changed["consents"] = merged
    return changed


def create(session: Session, user: CurrentUser, form: ApplicationForm) -> Application:
    app = Application(
        number=next_number(session),
        org_inn=user.org_inn,
        created_by=user.id,
        consents={},
        status_context={},
        next_action_at=utcnow() + timedelta(days=settings.draft_ttl_days),
    )
    _apply_form(session, app, form)
    session.add(app)
    sm.start(session, app, user.actor)
    return app


def update_draft(
    session: Session, user: CurrentUser, app: Application, form: ApplicationForm, version: int
) -> None:
    if app.status != S.DRAFT:
        raise sm.TransitionForbidden("Редактировать можно только черновик")
    _check_version(app, version)
    before = {k: getattr(app, k) for k in form.model_dump(exclude_unset=True, exclude={"version"})}
    changed = _apply_form(session, app, form)
    if changed:
        app.next_action_at = utcnow() + timedelta(days=settings.draft_ttl_days)
        _flush(session)
        audit.log(
            session,
            actor_type=user.role,
            actor_id=user.id,
            action="application.draft_updated",
            entity_type="application",
            entity_id=str(app.id),
            before={k: before[k] for k in changed if k in before},
            after=changed,
        )


def submit_errors(session: Session, app: Application) -> list[dict[str, Any]]:
    """Полнота анкеты, лимиты продукта, залог и согласия. Срок бизнеса проверяет конвейер по ЕГРЮЛ."""
    errors = [
        field_error(name, "REQUIRED")
        for name in (
            "product_code",
            "amount_rub",
            "term_months",
            "purpose",
            "declared_monthly_revenue_rub",
            "current_loans_payment_rub",
        )
        if getattr(app, name) in (None, "")
    ]
    product = (
        session.scalars(select(Product).where(Product.code == app.product_code)).first()
        if app.product_code
        else None
    )
    if app.product_code and (product is None or not product.is_active):
        errors.append(field_error("product_code", "PRODUCT_UNAVAILABLE"))
    if product is not None:
        if app.amount_rub is not None and app.amount_rub < product.min_amount_rub:
            errors.append(field_error("amount_rub", "AMOUNT_BELOW_MIN", min=product.min_amount_rub))
        if app.amount_rub is not None and app.amount_rub > product.max_amount_rub:
            errors.append(field_error("amount_rub", "AMOUNT_ABOVE_MAX", max=product.max_amount_rub))
        if app.term_months is not None and app.term_months < product.min_term_months:
            errors.append(field_error("term_months", "TERM_BELOW_MIN", min=product.min_term_months))
        if app.term_months is not None and app.term_months > product.max_term_months:
            errors.append(field_error("term_months", "TERM_ABOVE_MAX", max=product.max_term_months))
        if (product.risk_params or {}).get("collateral_required") and not app.collateral:
            errors.append(field_error("collateral", "COLLATERAL_REQUIRED"))
    for kind in ("bki", "pd"):
        if not ((app.consents or {}).get(kind) or {}).get("given"):
            errors.append(field_error(f"consents.{kind}", "CONSENT_MISSING"))
    return errors


def submit(session: Session, user: CurrentUser, app: Application, version: int) -> None:
    require_org_action(user, "SUBMIT")
    _check_version(app, version)
    if app.status != S.DRAFT:
        raise sm.TransitionForbidden(f"Переход {app.status} → {S.SUBMITTED} запрещён")
    errors = submit_errors(session, app)
    if errors:
        raise validation(errors, "Заявка заполнена не полностью")
    sm.transition(session, app, S.SUBMITTED, user.actor, expected_version=version)


def cancel(session: Session, user: CurrentUser, app: Application, version: int) -> None:
    sm.transition(session, app, S.CANCELLED, user.actor, expected_version=version)
    for ir in session.scalars(select(InfoRequest).where(InfoRequest.application_id == app.id)):
        if ir.status == "OPEN":
            ir.status = "EXPIRED"


# --- Дозапрос и документы ---------------------------------------------------------------------


def list_info_requests(session: Session, app: Application) -> list[InfoRequest]:
    return list(
        session.scalars(
            select(InfoRequest)
            .where(InfoRequest.application_id == app.id)
            .order_by(InfoRequest.status != "OPEN", InfoRequest.created_at)
        )
    )


def answer_info_request(
    session: Session, user: CurrentUser, app: Application, request_id: uuid.UUID, body: InfoRequestResponse
) -> None:
    _check_version(app, body.version)
    ir = session.get(InfoRequest, request_id)
    if ir is None or ir.application_id != app.id:
        raise not_found("Дозапрос")
    if ir.status != "OPEN" or app.status != S.INFO_REQUESTED:
        raise sm.TransitionForbidden("Дозапрос уже закрыт")
    if not (body.text and body.text.strip()) and not body.document_ids:
        raise validation([field_error("text", "INFO_REQUEST_EMPTY")])
    own_docs = {str(d) for d in session.scalars(select(Document.id).where(Document.application_id == app.id))}
    unknown = [d for d in body.document_ids if d not in own_docs]
    if unknown:
        raise validation([field_error("document_ids", "INVALID_FORMAT")], "Документ не найден в заявке")

    ir.status, ir.answer_text, ir.document_ids, ir.answered_at = (
        "ANSWERED",
        body.text,
        body.document_ids,
        utcnow(),
    )
    still_open = session.scalar(
        select(func.count())
        .select_from(InfoRequest)
        .where(InfoRequest.application_id == app.id, InfoRequest.status == "OPEN", InfoRequest.id != ir.id)
    )
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="info_request.answered",
        entity_type="info_request",
        entity_id=str(ir.id),
        after={"documents": body.document_ids, "has_text": bool(body.text)},
    )
    if still_open:
        return
    # Ответ на дозапрос андеррайтера возвращает заявку к нему, ответ конвейеру — в проверку.
    to = S.MANUAL_REVIEW if ir.created_by_type == "UNDERWRITER" else S.VALIDATING
    sm.transition(session, app, to, user.actor, expected_version=body.version, reason=f"ANSWERED_{ir.what}")


def add_document(
    session: Session,
    user: CurrentUser,
    app: Application,
    *,
    kind: str,
    filename: str,
    content_type: str,
    content: bytes,
    info_request_id: uuid.UUID | None,
) -> Document:
    if app.status in sm.TERMINAL:
        raise sm.TransitionForbidden("Заявка закрыта")
    if len(content) > MAX_DOCUMENT_BYTES:
        raise ApiError(413, "PAYLOAD_TOO_LARGE", "Файл больше 10 МБ")
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise validation([field_error("file", "FILE_TYPE_NOT_ALLOWED")])
    if info_request_id is not None:
        ir = session.get(InfoRequest, info_request_id)
        if ir is None or ir.application_id != app.id:
            raise validation([field_error("info_request_id", "INVALID_FORMAT")])
    doc = Document(
        application_id=app.id,
        info_request_id=info_request_id,
        kind=kind,
        filename=filename[:255],
        content_type=content_type,
        size_bytes=len(content),
        content=content,
        uploaded_by=user.id,
        uploaded_at=utcnow(),
    )
    session.add(doc)
    session.flush()
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="document.uploaded",
        entity_type="document",
        entity_id=str(doc.id),
        after={"application_id": str(app.id), "kind": kind, "size_bytes": len(content)},
    )
    return doc


# --- Оферта и договор ------------------------------------------------------------------------


def accept_offer(
    session: Session, user: CurrentUser, app: Application, offer_id: uuid.UUID, version: int
) -> None:
    require_org_action(user, "ACCEPT_OFFER")
    offer = session.get(Offer, offer_id)
    if offer is None or offer.application_id != app.id:
        raise not_found("Предложение")
    if offer.status != "ACTIVE" or as_utc(offer.expires_at) < utcnow():
        raise sm.TransitionForbidden("Предложение больше не действует")
    sm.transition(session, app, S.OFFER_ACCEPTED, user.actor, expected_version=version, reason=offer.kind)
    for other in session.scalars(select(Offer).where(Offer.decision_id == offer.decision_id)):
        other.status = "ACCEPTED" if other.id == offer.id else "DECLINED"


def decline_offers(session: Session, user: CurrentUser, app: Application, version: int) -> None:
    require_org_action(user, "DECLINE_OFFERS")
    sm.transition(session, app, S.OFFER_DECLINED, user.actor, expected_version=version)
    for offer in session.scalars(
        select(Offer).where(Offer.application_id == app.id, Offer.status == "ACTIVE")
    ):
        offer.status = "DECLINED"


def get_contract(session: Session, app: Application) -> Contract:
    contract = session.scalars(select(Contract).where(Contract.application_id == app.id)).first()
    if contract is None:
        raise not_found("Договор")
    return contract


def issue_signing_code(session: Session, user: CurrentUser, app: Application) -> tuple[str, Any]:
    require_org_action(user, "SIGN")
    if app.status != S.SIGNING:
        raise sm.TransitionForbidden("Договор сейчас нельзя подписать")
    contract = get_contract(session, app)
    code = f"{secrets.randbelow(10**6):06d}"
    contract.signing_code_hash = hash_password(code)
    contract.signing_code_expires_at = utcnow() + timedelta(minutes=SIGNING_CODE_TTL_MINUTES)
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="contract.code_issued",
        entity_type="contract",
        entity_id=str(contract.id),
        # Сам код в аудит не пишем — только отпечаток, чтобы связать с подписанием.
        after={"code_fingerprint": hashlib.sha256(code.encode()).hexdigest()[:12]},
    )
    return code, contract.signing_code_expires_at


def sign(session: Session, user: CurrentUser, app: Application, body: SignRequest) -> None:
    require_org_action(user, "SIGN")
    _check_version(app, body.version)
    if app.status != S.SIGNING:
        raise sm.TransitionForbidden(f"Переход {app.status} → {S.SIGNED} запрещён")
    contract = get_contract(session, app)
    expires = contract.signing_code_expires_at
    expired = expires is None or as_utc(expires) < utcnow()
    if expired or not verify_password(body.code, contract.signing_code_hash):
        raise ApiError(422, "SIGNING_CODE_INVALID", "Код не подходит или устарел")
    contract.status, contract.signed_at, contract.signing_code_hash = "SIGNED", utcnow(), None
    sm.transition(session, app, S.SIGNED, user.actor, expected_version=body.version)
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="contract.signed",
        entity_type="contract",
        entity_id=str(contract.id),
        after={"signed_at": contract.signed_at.isoformat()},
    )
