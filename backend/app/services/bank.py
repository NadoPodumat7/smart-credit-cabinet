"""Кабинет сотрудника: очередь, «взять в работу», ручное решение и дозапрос."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit, policy
from app import state_machine as sm
from app.errors import ApiError, field_error, not_found, validation
from app.models import Application, InfoRequest, Product, UserRole
from app.models import ApplicationStatus as S
from app.pipeline.risk import DecisionOut, InfoRequestDraft, OfferDraft, rate_for
from app.schemas import BankInfoRequestCreate, ManualDecisionRequest
from app.security import CurrentUser
from app.services.applications import _check_version, _flush
from app.services.decisions import apply_decision, create_info_request
from app.views import latest_score, queue_item_view

DEFAULT_QUEUE = (S.MANUAL_REVIEW, S.INFO_REQUESTED)
SLA_ORDER = {"BREACHED": 0, "WARNING": 1, "OK": 2}


def get(session: Session, app_id: uuid.UUID) -> Application:
    app = session.get(Application, app_id)
    if app is None:
        raise not_found("Заявка")
    return app


def queue(
    session: Session,
    user: CurrentUser,
    *,
    statuses: list[str] | None,
    product: str | None,
    assignee: str,
    sla_state: str | None,
    limit: int,
    offset: int,
) -> dict:
    query = select(Application).where(Application.status.in_(statuses or DEFAULT_QUEUE))
    if product:
        query = query.where(Application.product_code == product)
    if assignee == "me":
        query = query.where(Application.assignee_id == user.id)
    elif assignee == "none":
        query = query.where(Application.assignee_id.is_(None))
    items = [queue_item_view(session, app) for app in session.scalars(query)]
    if sla_state:
        items = [i for i in items if i["sla"] == sla_state]
    # Просроченные по SLA — сверху, внутри — кто дольше ждёт.
    items.sort(key=lambda i: (SLA_ORDER[i["sla"]], i["sla_due_at"]))
    return {"items": items[offset : offset + limit], "total": len(items)}


def _require_manual_review(app: Application) -> None:
    if app.status != S.MANUAL_REVIEW:
        raise sm.TransitionForbidden("Заявка не на ручной проверке")


def assign(session: Session, user: CurrentUser, app: Application, version: int) -> None:
    _check_version(app, version)
    _require_manual_review(app)
    if app.assignee_id not in (None, user.id):
        raise ApiError(409, "ALREADY_ASSIGNED", "Заявку уже взял в работу другой сотрудник")
    app.assignee_id = user.id
    _flush(session)
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="application.assigned",
        entity_type="application",
        entity_id=str(app.id),
        after={"assignee_id": str(user.id)},
    )


def release(session: Session, user: CurrentUser, app: Application, version: int) -> None:
    _check_version(app, version)
    if app.assignee_id != user.id and user.role != UserRole.ADMIN:
        raise ApiError(409, "ALREADY_ASSIGNED", "Заявка закреплена за другим сотрудником")
    before = str(app.assignee_id) if app.assignee_id else None
    app.assignee_id = None
    _flush(session)
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="application.released",
        entity_type="application",
        entity_id=str(app.id),
        before={"assignee_id": before},
    )


def _take(session: Session, user: CurrentUser, app: Application) -> None:
    """Решение принимает тот, за кем закреплена заявка; свободную закрепляем автоматически."""
    _require_manual_review(app)
    if app.assignee_id not in (None, user.id):
        raise ApiError(409, "ALREADY_ASSIGNED", "Заявка закреплена за другим сотрудником")
    app.assignee_id = user.id


def _offer_drafts(session: Session, app: Application, body: ManualDecisionRequest) -> list[OfferDraft]:
    expected = {"APPROVED": (1, 1), "COUNTER_OFFER": (1, 3)}.get(body.outcome, (0, 0))
    if not expected[0] <= len(body.offers) <= expected[1]:
        raise validation([field_error("offers", "REQUIRED" if not body.offers else "INVALID_FORMAT")])
    score = latest_score(session, app.id)
    _, params = policy.active(session)
    grade = score.grade if score and score.grade in params["risk_premium_pp"] else "D"
    drafts, errors = [], []
    for i, o in enumerate(body.offers):
        product = session.scalars(select(Product).where(Product.code == o.product_code)).first()
        if product is None or not product.is_active:
            errors.append(field_error(f"offers.{i}.product_code", "PRODUCT_UNAVAILABLE"))
            continue
        if not product.min_amount_rub <= o.amount_rub <= product.max_amount_rub:
            code = "AMOUNT_BELOW_MIN" if o.amount_rub < product.min_amount_rub else "AMOUNT_ABOVE_MAX"
            errors.append(
                field_error(
                    f"offers.{i}.amount_rub", code, min=product.min_amount_rub, max=product.max_amount_rub
                )
            )
        if not product.min_term_months <= o.term_months <= product.max_term_months:
            code = "TERM_BELOW_MIN" if o.term_months < product.min_term_months else "TERM_ABOVE_MAX"
            errors.append(
                field_error(
                    f"offers.{i}.term_months", code, min=product.min_term_months, max=product.max_term_months
                )
            )
        # Ставку андеррайтер не вводит: она по политике, как у автоматического решения.
        rate = rate_for(
            {"risk_params": product.risk_params},
            grade,
            params,
            collateral=bool(app.collateral),
            umbrella=o.umbrella_guarantee,
        )
        drafts.append(
            OfferDraft(
                o.kind, o.product_code, o.amount_rub, o.term_months, round(rate, 2), o.umbrella_guarantee
            )
        )
    if errors:
        raise validation(errors)
    return drafts


def decide(session: Session, user: CurrentUser, app: Application, body: ManualDecisionRequest) -> None:
    _check_version(app, body.version)
    _take(session, user, app)
    if body.outcome == "INFO_REQUESTED" and body.info_request is None:
        raise validation([field_error("info_request", "REQUIRED")])
    out = DecisionOut(
        outcome=body.outcome,
        reason_codes=body.reason_codes,
        offers=_offer_drafts(session, app, body),
        info_request=InfoRequestDraft(
            body.info_request.what, body.info_request.kind, body.info_request.comment
        )
        if body.info_request
        else None,
        retry_days=90 if body.outcome == "REJECTED" else None,
        policy_version=policy.active(session)[0],
    )
    apply_decision(
        session,
        app,
        out,
        user.actor,
        comment=body.comment,
        info_due_in_days=body.info_request.due_in_days if body.info_request else None,
    )


def request_info(
    session: Session, user: CurrentUser, app: Application, body: BankInfoRequestCreate
) -> InfoRequest:
    _check_version(app, body.version)
    _take(session, user, app)
    ir = create_info_request(
        session, app, InfoRequestDraft(body.what, body.kind, body.comment), user.actor, body.due_in_days
    )
    sm.transition(
        session,
        app,
        S.INFO_REQUESTED,
        user.actor,
        reason=body.what,
        comment=body.comment,
        context={"what": [body.what], "due_date": ir.due_at.isoformat()},
        next_action_at=ir.due_at,
    )
    return ir
