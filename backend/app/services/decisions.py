"""Оформление решения: Decision + оферты + дозапрос + переход статуса — в одной транзакции.

Используется и конвейером (AUTO), и андеррайтером (MANUAL), поэтому клиент видит
одинаковый результат независимо от того, кто решил.
"""

from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app import state_machine as sm
from app.config import settings
from app.models import Application, Decision, InfoRequest, Offer, utcnow
from app.models import ApplicationStatus as S
from app.pipeline.risk import DecisionOut, InfoRequestDraft, OfferDraft
from risk.calc import calculate


def create_offers(
    session: Session, app: Application, decision: Decision, drafts: list[OfferDraft]
) -> list[Offer]:
    expires = utcnow() + timedelta(days=settings.offer_ttl_days)
    first_payment_from = date.today()
    offers = []
    for d in drafts:
        calc = calculate(d.amount_rub, d.term_months, d.rate_pct, first_payment_from)
        offer = Offer(
            application_id=app.id,
            decision_id=decision.id,
            kind=d.kind,
            product_code=d.product_code,
            amount_rub=d.amount_rub,
            term_months=d.term_months,
            rate_pct=d.rate_pct,
            monthly_payment_rub=calc["monthly_payment_rub"],
            overpayment_rub=calc["overpayment_rub"],
            umbrella_guarantee=d.umbrella_guarantee,
            schedule=calc["schedule"],
            expires_at=expires,
        )
        session.add(offer)
        offers.append(offer)
    return offers


def create_info_request(
    session: Session,
    app: Application,
    draft: InfoRequestDraft,
    actor: sm.Actor,
    due_in_days: int | None = None,
) -> InfoRequest:
    ir = InfoRequest(
        application_id=app.id,
        what=draft.what,
        kind=draft.kind,
        comment=draft.comment,
        created_by_type=actor.type,
        created_by_id=actor.id,
        created_by_name=actor.name,
        created_at=utcnow(),
        due_at=utcnow() + timedelta(days=due_in_days or settings.info_request_due_days),
    )
    session.add(ir)
    return ir


def _save_decision(
    session: Session,
    app: Application,
    out: DecisionOut,
    actor: sm.Actor,
    *,
    comment: str | None,
    recommendation: bool,
) -> Decision:
    decision = Decision(
        application_id=app.id,
        outcome=out.outcome,
        decided_by="MANUAL" if actor.type == "UNDERWRITER" else "AUTO",
        author_id=actor.id,
        author_name=actor.name,
        comment=comment,
        reason_codes=out.reason_codes,
        stop_factors=out.stop_factors,
        policy_version=out.policy_version,
        is_recommendation=recommendation,
        decided_at=utcnow(),
    )
    session.add(decision)
    session.flush()
    create_offers(session, app, decision, out.offers)
    return decision


def apply_decision(
    session: Session,
    app: Application,
    out: DecisionOut,
    actor: sm.Actor,
    *,
    comment: str | None = None,
    expected_version: int | None = None,
    info_due_in_days: int | None = None,
) -> Decision:
    """Сохраняет решение и переводит заявку в его исход."""
    decision = _save_decision(session, app, out, actor, comment=comment, recommendation=False)
    if out.recommendation is not None:
        _save_decision(
            session, app, out.recommendation, sm.Actor.system("decide"), comment=None, recommendation=True
        )

    context: dict[str, Any] = {}
    next_action_at = None
    if out.outcome in (S.APPROVED, S.COUNTER_OFFER):
        next_action_at = utcnow() + timedelta(days=settings.offer_ttl_days)
        context = {"expires_at": next_action_at.isoformat()}
    elif out.outcome == S.INFO_REQUESTED and out.info_request is not None:
        # Срок — от андеррайтера или из политики (info_request_due_days), иначе из настроек.
        due = info_due_in_days or out.info_request.due_in_days
        ir = create_info_request(session, app, out.info_request, actor, due)
        next_action_at = ir.due_at
        context = {"what": [ir.what], "due_date": ir.due_at.isoformat()}
    elif out.outcome == S.REJECTED:
        context = {"retry_days": out.retry_days or 90}

    sm.transition(
        session,
        app,
        out.outcome,
        actor,
        expected_version=expected_version,
        reason=out.reason_codes[0] if out.reason_codes else None,
        comment=comment,
        context=context,
        next_action_at=next_action_at,
    )
    return decision
