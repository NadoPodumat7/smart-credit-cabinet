"""Конвейер заявки: run_pipeline() продвигает заявку из её текущего статуса, пока есть
автоматический шаг. Каждый шаг — своя транзакция (клиент видит прогресс), функция
идемпотентна: повторный вызов ничего не делает, если шаг уже выполнен.

Вызывается воркером по событию outbox; run_timer() — по applications.next_action_at.
HTTP к источникам идёт вне блокировки заявки, запись результата — под ней.
"""

import asyncio
import logging
import uuid
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import policy
from app import state_machine as sm
from app.config import settings
from app.context import set_correlation_id
from app.models import (
    Application,
    Contract,
    Disbursement,
    ExternalCheck,
    InfoRequest,
    Offer,
    Product,
    ScoreResult,
    StatusHistory,
    as_utc,
    utcnow,
)
from app.models import ApplicationStatus as S
from app.pipeline import risk
from app.pipeline.sources import SOURCES, Sources, fetch_all
from app.services.applications import submit_errors
from app.services.decisions import apply_decision, create_info_request

log = logging.getLogger("pipeline")

SessionFactory = Callable[[], Session]
SYSTEM = sm.Actor.system("pipeline")
# Статусы, из которых конвейер двигает заявку сам.
AUTOMATIC = frozenset(
    {S.SUBMITTED, S.VALIDATING, S.ENRICHING, S.SCORING, S.DECISION, S.OFFER_ACCEPTED, S.SIGNED, S.DISBURSING}
)


def _lock(session: Session, app_id: uuid.UUID) -> Application | None:
    """Заявка под FOR UPDATE SKIP LOCKED: второй воркер её пропустит (в SQLite тестов — без блокировки)."""
    return session.scalars(
        select(Application).where(Application.id == app_id).with_for_update(skip_locked=True)
    ).first()


def _product(session: Session, code: str) -> dict[str, Any]:
    p = session.scalars(select(Product).where(Product.code == code)).one()
    return {
        "code": p.code,
        "min_amount_rub": p.min_amount_rub,
        "max_amount_rub": p.max_amount_rub,
        "min_term_months": p.min_term_months,
        "max_term_months": p.max_term_months,
        "min_business_age_months": p.min_business_age_months,
        "risk_params": p.risk_params,
    }


def _application_dict(app: Application) -> dict[str, Any]:
    return {
        "amount_rub": app.amount_rub,
        "term_months": app.term_months,
        "declared_monthly_revenue_rub": app.declared_monthly_revenue_rub,
        "collateral": app.collateral,
    }


def _checks(session: Session, app_id: uuid.UUID) -> dict[str, ExternalCheck]:
    return {
        c.source: c
        for c in session.scalars(select(ExternalCheck).where(ExternalCheck.application_id == app_id))
    }


def _extra_turnover(session: Session, app_id: uuid.UUID) -> int:
    return sum(
        int((ir.answer_data or {}).get("additional_monthly_turnover_rub", 0))
        for ir in session.scalars(
            select(InfoRequest).where(InfoRequest.application_id == app_id, InfoRequest.status == "ANSWERED")
        )
    )


# --- Шаги ------------------------------------------------------------------------------------


def _validate(session: Session, app: Application, _: Sources) -> None:
    errors = submit_errors(session, app)
    if not errors:
        sm.transition(session, app, S.ENRICHING, SYSTEM)
        return
    ir = create_info_request(
        session,
        app,
        risk.InfoRequestDraft("FORM_INCOMPLETE", "TEXT", ", ".join(e["field"] for e in errors)),
        SYSTEM,
    )
    sm.transition(
        session,
        app,
        S.INFO_REQUESTED,
        SYSTEM,
        reason="FORM_INCOMPLETE",
        context={"what": ["FORM_INCOMPLETE"], "due_date": ir.due_at.isoformat()},
        next_action_at=ir.due_at,
    )


async def _gather_external(
    sources: Sources, inn: str, consent_id: str | None, only: list[str], statements: list[tuple]
):
    checks = await fetch_all(sources, inn, consent_id, only)
    analyzed = []
    for ir_id, document_id in statements:
        try:
            analyzed.append((ir_id, await sources.analyze_statement(inn, document_id)))
        except Exception as exc:  # выписку разберёт андеррайтер, конвейер не падает
            log.warning("statement analysis failed: %s", exc)
    return checks, analyzed


def enrich(session_factory: SessionFactory, app_id: uuid.UUID, sources: Sources) -> None:
    """ENRICHING: запрашиваем только источники без успешного ответа; HTTP — вне блокировки."""
    with session_factory() as session:
        app = session.get(Application, app_id)
        if app is None or app.status != S.ENRICHING:
            return
        done = {s for s, c in _checks(session, app_id).items() if c.status == "OK"}
        missing = [s for s in SOURCES if s not in done]
        consent_id = ((app.consents or {}).get("bki") or {}).get("consent_id")
        statements = [
            (ir.id, ir.document_ids[0])
            for ir in session.scalars(
                select(InfoRequest).where(
                    InfoRequest.application_id == app_id, InfoRequest.status == "ANSWERED"
                )
            )
            if ir.what == "BANK_STATEMENT_6M"
            and ir.document_ids
            and "additional_monthly_turnover_rub" not in (ir.answer_data or {})
        ]
        inn = app.org_inn

    results, analyzed = asyncio.run(_gather_external(sources, inn, consent_id, missing, statements))

    with session_factory() as session:
        app = _lock(session, app_id)
        if app is None or app.status != S.ENRICHING:
            return
        existing = _checks(session, app_id)
        for r in results:
            check = existing.get(r.source) or ExternalCheck(application_id=app_id, source=r.source)
            check.status, check.attempts, check.latency_ms, check.error = (
                r.status,
                r.attempts,
                r.latency_ms,
                r.error,
            )
            if r.status == "OK":
                check.data, check.received_at = r.data, utcnow()
            session.add(check)
        for ir_id, data in analyzed:
            ir = session.get(InfoRequest, ir_id)
            ir.answer_data = {
                **(ir.answer_data or {}),
                "additional_monthly_turnover_rub": int(data.get("additional_monthly_turnover", 0)),
            }
        failed = [r for r in results if r.status != "OK"]
        egrul_missing = next((r for r in failed if r.source == "EGRUL" and r.not_found), None)
        if egrul_missing:
            # Компании нет в реестре — это стоп-фактор, а не сбой источника: сразу к решению.
            sm.transition(session, app, S.DECISION, SYSTEM, reason="COMPANY_INACTIVE")
            stop = ["COMPANY_INACTIVE"]
            apply_decision(session, app, risk.DecisionOut("REJECTED", stop, stop, retry_days=90), SYSTEM)
        elif failed:
            sm.transition(
                session,
                app,
                S.ENRICHMENT_PENDING,
                SYSTEM,
                reason=failed[0].source,
                context={"source": failed[0].source},
                next_action_at=utcnow() + timedelta(seconds=settings.enrichment_retry_seconds),
            )
        else:
            sm.transition(session, app, S.SCORING, SYSTEM)
        session.commit()


def _features(session: Session, app: Application) -> tuple[dict[str, Any], dict[str, Any]]:
    product = _product(session, app.product_code)
    sources = {s: c.data or {} for s, c in _checks(session, app.id).items()}
    features = risk.build_features(
        _application_dict(app),
        sources,
        product,
        key_rate_pct=policy.active(session)[1]["key_rate_pct"],
        today=date.today(),
        extra_turnover_rub=_extra_turnover(session, app.id),
    )
    return features, product


def _score(session: Session, app: Application, _: Sources) -> None:
    features, _product_dict = _features(session, app)
    s = risk.score(features)
    session.add(
        ScoreResult(
            application_id=app.id,
            model_version=s.model_version,
            score=s.score,
            grade=s.grade,
            pd=s.pd,
            factors=s.factors,
            reason_codes=s.reason_codes,
            skipped=s.skipped,
            features=features,
            created_at=utcnow(),
        )
    )
    sm.transition(session, app, S.DECISION, SYSTEM, reason="SKIPPED_STOP_FACTOR" if s.skipped else None)


def _decide(session: Session, app: Application, _: Sources) -> None:
    # Решение — по сохранённому снапшоту признаков: его же видит андеррайтер, расчёт воспроизводим.
    stored = session.scalars(
        select(ScoreResult)
        .where(ScoreResult.application_id == app.id)
        .order_by(ScoreResult.created_at.desc())
    ).first()
    features = stored.features if stored else _features(session, app)[0]
    product = _product(session, app.product_code)
    s = risk.score(features)
    version, params = policy.active(session)
    out = risk.decide(_application_dict(app), features, s, product, policy=params)
    # Решение помнит версию политики, по которой принято, — его можно воспроизвести.
    for verdict in (out, out.recommendation):
        if verdict is not None:
            verdict.policy_version = version
    apply_decision(session, app, out, sm.Actor.system("decide"))


def _prepare_contract(session: Session, app: Application, _: Sources) -> None:
    offer = session.scalars(
        select(Offer).where(Offer.application_id == app.id, Offer.status == "ACCEPTED")
    ).first()
    if offer is None:
        raise RuntimeError(f"У заявки {app.number} нет принятой оферты")
    if session.scalars(select(Contract).where(Contract.application_id == app.id)).first() is None:
        session.add(
            Contract(application_id=app.id, offer_id=offer.id, number=app.number.replace("CR-", "KD-"))
        )
    expires = utcnow() + timedelta(days=settings.signing_ttl_days)
    sm.transition(
        session, app, S.SIGNING, SYSTEM, context={"expires_at": expires.isoformat()}, next_action_at=expires
    )


def _start_disbursement(session: Session, app: Application, _: Sources) -> None:
    contract = session.scalars(select(Contract).where(Contract.application_id == app.id)).one()
    offer = session.get(Offer, contract.offer_id)
    if session.scalars(select(Disbursement).where(Disbursement.application_id == app.id)).first() is None:
        session.add(Disbursement(application_id=app.id, amount_rub=offer.amount_rub))
    sm.transition(session, app, S.DISBURSING, SYSTEM)


def disburse(session_factory: SessionFactory, app_id: uuid.UUID, sources: Sources) -> None:
    """DISBURSING: вызов АБС с ключом идемпотентности = id заявки; сбой → повтор по таймеру."""
    with session_factory() as session:
        app = session.get(Application, app_id)
        if app is None or app.status != S.DISBURSING:
            return
        d = session.scalars(select(Disbursement).where(Disbursement.application_id == app_id)).one()
        inn, amount = app.org_inn, d.amount_rub
    try:
        result, error = asyncio.run(sources.disburse(str(app_id), inn, amount)), None
    except Exception as exc:
        result, error = None, str(exc)

    with session_factory() as session:
        app = _lock(session, app_id)
        if app is None or app.status != S.DISBURSING:
            return
        d = session.scalars(select(Disbursement).where(Disbursement.application_id == app_id)).one()
        d.attempts += 1
        if result is None:
            d.status, d.last_error = "FAILED", error
            sm.transition(
                session,
                app,
                S.DISBURSEMENT_FAILED,
                SYSTEM,
                reason="ABS_ERROR",
                next_action_at=utcnow() + timedelta(seconds=settings.disbursement_retry_seconds),
            )
        else:
            contract = session.scalars(select(Contract).where(Contract.application_id == app_id)).one()
            first_payment = (session.get(Offer, contract.offer_id).schedule or [{}])[0].get("date")
            d.status, d.loan_id, d.disbursed_at = "DONE", result.get("loan_id"), utcnow()
            d.account_mask = f"•• {inn[-4:]}"
            sm.transition(
                session,
                app,
                S.DISBURSED,
                SYSTEM,
                context={
                    "amount": d.amount_rub,
                    "account_mask": d.account_mask,
                    "first_payment_date": first_payment,
                },
            )
        session.commit()


# Шаги, которым хватает одной транзакции.
STEPS: dict[S, Callable[[Session, Application, Sources], None]] = {
    S.SUBMITTED: lambda s, a, _: sm.transition(s, a, S.VALIDATING, SYSTEM),
    S.VALIDATING: _validate,
    S.SCORING: _score,
    S.DECISION: _decide,
    S.OFFER_ACCEPTED: _prepare_contract,
    S.SIGNED: _start_disbursement,
}
# Шаги с внешними вызовами: HTTP вне блокировки, запись — отдельной транзакцией.
EXTERNAL_STEPS = {S.ENRICHING: enrich, S.DISBURSING: disburse}


def run_pipeline(
    session_factory: SessionFactory, app_id: uuid.UUID, sources: Sources, max_steps: int = 20
) -> None:
    for _ in range(max_steps):
        with session_factory() as session:
            app = _lock(session, app_id)
            if app is None:
                return
            status = S(app.status)
            if status in STEPS:
                set_correlation_id(_last_correlation_id(session, app_id))
                STEPS[status](session, app, sources)
                session.commit()
                continue
        if status in EXTERNAL_STEPS:
            EXTERNAL_STEPS[status](session_factory, app_id, sources)
            with session_factory() as session:
                if session.get(Application, app_id).status == status:
                    return  # шаг не продвинул заявку (ждём таймер или другой воркер)
            continue
        return


def _last_correlation_id(session: Session, app_id: uuid.UUID) -> str | None:
    """Шаги конвейера продолжают correlation-id запроса, с которого всё началось."""
    return session.scalars(
        select(StatusHistory.correlation_id)
        .where(StatusHistory.application_id == app_id)
        .order_by(StatusHistory.id.desc())
    ).first()


def run_timer(session_factory: SessionFactory, app_id: uuid.UUID, sources: Sources) -> None:
    """Сработал next_action_at: истечение сроков и повторы."""
    with session_factory() as session:
        app = _lock(session, app_id)
        if app is None or app.next_action_at is None or as_utc(app.next_action_at) > utcnow():
            return
        status = S(app.status)
        timer = sm.Actor.system("timer")
        if status in (S.DRAFT, S.INFO_REQUESTED, S.APPROVED, S.COUNTER_OFFER, S.SIGNING):
            sm.transition(session, app, S.EXPIRED, timer, reason=f"{status}_EXPIRED")
            for ir in session.scalars(select(InfoRequest).where(InfoRequest.application_id == app_id)):
                if ir.status == "OPEN":
                    ir.status = "EXPIRED"
            for offer in session.scalars(select(Offer).where(Offer.application_id == app_id)):
                if offer.status == "ACTIVE":
                    offer.status = "EXPIRED"
        elif status == S.ENRICHMENT_PENDING:
            entered = session.scalars(
                select(StatusHistory.occurred_at)
                .where(
                    StatusHistory.application_id == app_id, StatusHistory.to_status == S.ENRICHMENT_PENDING
                )
                .order_by(StatusHistory.id)
            ).first()
            waited = utcnow() - as_utc(entered) if entered else timedelta()
            if waited > timedelta(minutes=settings.enrichment_max_wait_minutes):
                sm.transition(session, app, S.MANUAL_REVIEW, timer, reason="SOURCE_TIMEOUT")
            else:
                sm.transition(session, app, S.ENRICHING, timer, reason="RETRY")
        elif status == S.DISBURSEMENT_FAILED:
            sm.transition(session, app, S.DISBURSING, timer, reason="RETRY")
        else:
            app.next_action_at = None
        session.commit()
    run_pipeline(session_factory, app_id, sources)
