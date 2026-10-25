"""Ответы API по схемам backend/openapi.yaml. tests/test_api.py сверяет их с JSON Schema спеки."""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import state_machine as sm
from app.models import (
    Application,
    Contract,
    Decision,
    Disbursement,
    Document,
    ExternalCheck,
    InfoRequest,
    Offer,
    Product,
    ScoreResult,
    StatusHistory,
    User,
    as_utc,
    utcnow,
)
from app.models import ApplicationStatus as S
from app.security import mask_pd, org_allows
from risk.policy import base_rate_pct

SLA_HOURS = 8
SLA_WARNING_HOURS = 2
# Статусы, в которых клиенту показываем решение.
DECISION_VISIBLE = {
    S.APPROVED,
    S.COUNTER_OFFER,
    S.REJECTED,
    S.INFO_REQUESTED,
    S.OFFER_ACCEPTED,
    S.SIGNING,
    S.SIGNED,
    S.DISBURSING,
    S.DISBURSEMENT_FAILED,
    S.DISBURSED,
    S.OFFER_DECLINED,
}
FORM_FIELDS = (
    "product_code",
    "amount_rub",
    "term_months",
    "purpose",
    "goal",
    "declared_monthly_revenue_rub",
    "current_loans_payment_rub",
)


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def actor_view(actor_type: str, actor_id: uuid.UUID | None, name: str | None) -> dict[str, Any]:
    return {"type": actor_type, "user_id": str(actor_id) if actor_id else None, "name": name}


def product_view(product: Product, policy: dict[str, Any]) -> dict[str, Any]:
    params = product.risk_params or {}
    return {
        "code": product.code,
        "name": product.name,
        "description": product.description,
        "min_amount_rub": product.min_amount_rub,
        "max_amount_rub": product.max_amount_rub,
        "min_term_months": product.min_term_months,
        "max_term_months": product.max_term_months,
        "min_business_age_months": product.min_business_age_months,
        "collateral_required": bool(params.get("collateral_required")),
        "base_rate_pct": base_rate_pct({"risk_params": params}, policy),
    }


def company_view(egrul: dict[str, Any], inn: str) -> dict[str, Any]:
    is_ie = egrul.get("type") == "IE"
    view = {
        "inn": inn,
        "type": egrul.get("type", "LLC"),
        "name": egrul.get("name", ""),
        "ogrn": egrul.get("ogrnip") if is_ie else egrul.get("ogrn"),
        "kpp": egrul.get("kpp"),
        "registration_date": egrul.get("registration_date"),
        "status": egrul.get("status"),
        "address": egrul.get("address"),
        "director": egrul.get("director"),
        "okved_main": egrul.get("okved"),
        "okved_name": egrul.get("okved_name"),
        "source": "EGRIP" if is_ie else "EGRUL",
    }
    return {k: v for k, v in view.items() if v is not None}


def offer_view(offer: Offer) -> dict[str, Any]:
    return {
        "id": str(offer.id),
        "kind": offer.kind,
        "product_code": offer.product_code,
        "amount_rub": offer.amount_rub,
        "term_months": offer.term_months,
        "rate_pct": offer.rate_pct,
        "monthly_payment_rub": offer.monthly_payment_rub,
        "overpayment_rub": offer.overpayment_rub,
        "umbrella_guarantee": offer.umbrella_guarantee,
        "expires_at": iso(offer.expires_at),
        "schedule": offer.schedule,
        "status": offer.status,
    }


def offers_of(session: Session, decision_id: uuid.UUID) -> list[Offer]:
    return list(
        session.scalars(select(Offer).where(Offer.decision_id == decision_id).order_by(Offer.amount_rub))
    )


def client_decision_view(session: Session, decision: Decision) -> dict[str, Any]:
    return {
        "outcome": decision.outcome,
        "reason_codes": decision.reason_codes,
        "offers": [offer_view(o) for o in offers_of(session, decision.id)],
        "explanation": decision.explanation,
        "decided_at": iso(decision.decided_at),
    }


def decision_view(session: Session, decision: Decision) -> dict[str, Any]:
    return {
        **client_decision_view(session, decision),
        "id": str(decision.id),
        "decided_by": decision.decided_by,
        "author": actor_view(
            "UNDERWRITER" if decision.decided_by == "MANUAL" else "SYSTEM",
            decision.author_id,
            decision.author_name,
        ),
        "comment": decision.comment,
        "policy_version": decision.policy_version,
        "stop_factors": decision.stop_factors,
    }


def info_request_view(ir: InfoRequest) -> dict[str, Any]:
    return {
        "id": str(ir.id),
        "what": ir.what,
        "kind": ir.kind,
        "comment": ir.comment,
        "status": ir.status,
        "created_by": actor_view(ir.created_by_type, ir.created_by_id, ir.created_by_name),
        "created_at": iso(ir.created_at),
        "due_at": iso(ir.due_at),
        "answer_text": ir.answer_text,
        "document_ids": ir.document_ids,
        "answered_at": iso(ir.answered_at),
    }


def document_view(doc: Document) -> dict[str, Any]:
    return {
        "id": str(doc.id),
        "kind": doc.kind,
        "filename": doc.filename,
        "content_type": doc.content_type,
        "size_bytes": doc.size_bytes,
        "info_request_id": str(doc.info_request_id) if doc.info_request_id else None,
        "uploaded_at": iso(doc.uploaded_at),
        "extracted_fields": doc.extracted_fields,
    }


def history_view(row: StatusHistory) -> dict[str, Any]:
    return {
        "id": row.id,
        "from": row.from_status,
        "to": row.to_status,
        "actor": actor_view(row.actor_type, row.actor_id, row.actor_name),
        "reason": row.reason or row.comment,
        "comment": row.comment,
        "correlation_id": row.correlation_id,
        "occurred_at": iso(row.occurred_at),
    }


def latest_decision(session: Session, app_id: uuid.UUID, *, recommendation: bool = False) -> Decision | None:
    return session.scalars(
        select(Decision)
        .where(Decision.application_id == app_id, Decision.is_recommendation == recommendation)
        .order_by(Decision.decided_at.desc(), Decision.id.desc())
    ).first()


def latest_score(session: Session, app_id: uuid.UUID) -> ScoreResult | None:
    return session.scalars(
        select(ScoreResult)
        .where(ScoreResult.application_id == app_id)
        .order_by(ScoreResult.created_at.desc())
    ).first()


def egrul_data(session: Session, app_id: uuid.UUID) -> dict[str, Any] | None:
    check = session.scalars(
        select(ExternalCheck).where(ExternalCheck.application_id == app_id, ExternalCheck.source == "EGRUL")
    ).first()
    return check.data if check and check.status == "OK" else None


def application_view(session: Session, app: Application, org_role: str | None = None) -> dict[str, Any]:
    view: dict[str, Any] = {
        "id": str(app.id),
        "number": app.number,
        "status": app.status,
        "version": app.version,
        "created_at": iso(app.created_at),
        "updated_at": iso(app.updated_at),
        "submitted_at": iso(app.submitted_at),
        "collateral": app.collateral,
        "consents": app.consents or {},
        "status_context": app.status_context or {},
        "decision": None,
        "open_info_requests": [
            info_request_view(ir)
            for ir in session.scalars(
                select(InfoRequest)
                .where(InfoRequest.application_id == app.id, InfoRequest.status == "OPEN")
                .order_by(InfoRequest.created_at)
            )
        ],
        "available_actions": [a for a in sm.client_actions(app.status) if org_allows(org_role, a)],
    }
    for name in FORM_FIELDS:
        value = getattr(app, name)
        if value is not None:
            view[name] = value
    if view["submitted_at"] is None:
        del view["submitted_at"]
    egrul = egrul_data(session, app.id)
    if egrul:
        view["organization"] = company_view(egrul, app.org_inn)
    decision = latest_decision(session, app.id)
    if decision and app.status in DECISION_VISIBLE and decision.outcome != S.MANUAL_REVIEW:
        view["decision"] = client_decision_view(session, decision)
    return view


def score_view(score: ScoreResult) -> dict[str, Any]:
    return {
        "score": score.score,
        "grade": score.grade,
        "pd": score.pd,
        "model_version": score.model_version,
        "factors": score.factors,
        "reason_codes": score.reason_codes,
        "skipped": score.skipped,
        "challenger": score.challenger,
    }


def check_view(check: ExternalCheck) -> dict[str, Any]:
    return {
        "source": check.source,
        "status": check.status,
        "attempts": check.attempts,
        "latency_ms": check.latency_ms,
        "circuit_breaker": check.circuit_breaker or "CLOSED",
        "received_at": iso(check.received_at),
        "error": check.error,
        "data": check.data or {},
    }


def status_entered_at(session: Session, app: Application) -> datetime:
    row = session.scalars(
        select(StatusHistory).where(StatusHistory.application_id == app.id).order_by(StatusHistory.id.desc())
    ).first()
    return row.occurred_at if row else app.updated_at


def sla(session: Session, app: Application) -> tuple[str, datetime]:
    entered = as_utc(status_entered_at(session, app))
    due = entered + timedelta(hours=SLA_HOURS)
    left = due - utcnow()
    state = (
        "BREACHED"
        if left.total_seconds() < 0
        else ("WARNING" if left < timedelta(hours=SLA_WARNING_HOURS) else "OK")
    )
    return state, due


def assignee_view(session: Session, app: Application) -> dict[str, Any] | None:
    if not app.assignee_id:
        return None
    user = session.get(User, app.assignee_id)
    return actor_view("UNDERWRITER", app.assignee_id, user.full_name if user else None)


def bank_actions(app: Application, user_id: uuid.UUID) -> list[str]:
    if app.status != S.MANUAL_REVIEW:
        return []
    if app.assignee_id is None:
        return ["ASSIGN"]
    if app.assignee_id == user_id:
        return ["RELEASE", "DECIDE", "REQUEST_INFO"]
    return []


def queue_item_view(session: Session, app: Application) -> dict[str, Any]:
    egrul = egrul_data(session, app.id) or {}
    score = latest_score(session, app.id)
    decision = latest_decision(session, app.id)
    state, due = sla(session, app)
    view = application_view(session, app)
    summary = {k: view[k] for k in ("id", "number", "status", "version", "created_at", "updated_at")}
    for k in ("product_code", "amount_rub", "term_months"):
        if k in view:
            summary[k] = view[k]
    return {
        **summary,
        "organization_name": egrul.get("name") or "—",
        "organization_inn_masked": mask_pd(app.org_inn),
        "grade": score.grade if score else None,
        "manual_reason_codes": decision.reason_codes
        if decision and decision.outcome == S.MANUAL_REVIEW
        else [],
        "assignee": assignee_view(session, app),
        "sla": state,
        "sla_due_at": iso(due),
    }


def dossier_view(session: Session, app: Application, user_id: uuid.UUID) -> dict[str, Any]:
    score = latest_score(session, app.id)
    recommendation = latest_decision(session, app.id, recommendation=True)
    state, due = sla(session, app)
    return {
        "application": application_view(session, app),
        "assignee": assignee_view(session, app),
        "sla": state,
        "sla_due_at": iso(due),
        "external_checks": [
            check_view(c)
            for c in session.scalars(
                select(ExternalCheck)
                .where(ExternalCheck.application_id == app.id)
                .order_by(ExternalCheck.source)
            )
        ],
        "features": score.features if score else {},
        "score": score_view(score) if score else None,
        "recommendation": decision_view(session, recommendation) if recommendation else None,
        "decisions": [
            decision_view(session, d)
            for d in session.scalars(
                select(Decision)
                .where(Decision.application_id == app.id, Decision.is_recommendation.is_(False))
                .order_by(Decision.decided_at, Decision.id)
            )
        ],
        "info_requests": [
            info_request_view(ir)
            for ir in session.scalars(
                select(InfoRequest)
                .where(InfoRequest.application_id == app.id)
                .order_by(InfoRequest.created_at)
            )
        ],
        "documents": [
            document_view(d)
            for d in session.scalars(
                select(Document).where(Document.application_id == app.id).order_by(Document.uploaded_at)
            )
        ],
        "history": [
            history_view(h)
            for h in session.scalars(
                select(StatusHistory).where(StatusHistory.application_id == app.id).order_by(StatusHistory.id)
            )
        ],
        "ai_summary": None,
        "available_actions": bank_actions(app, user_id),
    }


def contract_view(session: Session, contract: Contract) -> dict[str, Any]:
    offer = session.get(Offer, contract.offer_id)
    disbursement = session.scalars(
        select(Disbursement).where(Disbursement.application_id == contract.application_id)
    ).first()
    return {
        "id": str(contract.id),
        "number": contract.number,
        "status": contract.status,
        "offer": offer_view(offer),
        "schedule": offer.schedule,
        "signed_at": iso(contract.signed_at),
        "disbursement": None
        if disbursement is None
        else {
            "status": disbursement.status,
            "attempts": disbursement.attempts,
            "loan_id": disbursement.loan_id,
            "amount_rub": disbursement.amount_rub,
            "account_mask": disbursement.account_mask or "",
            "disbursed_at": iso(disbursement.disbursed_at),
        },
    }
