import itertools
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app import state_machine as sm
from app.context import set_correlation_id
from app.models import ActorType, Application, AuditLog, OutboxEvent, StatusHistory, User, UserRole
from app.models import ApplicationStatus as S

CLIENT = sm.Actor(ActorType.CLIENT, uuid.uuid4(), "Клиент Тестовый")
UW = sm.Actor(ActorType.UNDERWRITER, uuid.uuid4(), "Андеррайтер Тестовый")
SYSTEM = sm.Actor.system()

GREEN_PATH = [
    (S.SUBMITTED, CLIENT),
    (S.VALIDATING, SYSTEM),
    (S.ENRICHING, SYSTEM),
    (S.SCORING, SYSTEM),
    (S.DECISION, SYSTEM),
    (S.APPROVED, SYSTEM),
    (S.OFFER_ACCEPTED, CLIENT),
    (S.SIGNING, SYSTEM),
    (S.SIGNED, CLIENT),
    (S.DISBURSING, SYSTEM),
    (S.DISBURSED, SYSTEM),
]


# --- Таблица переходов без БД --------------------------------------------------------------


def test_statuses_match_copy() -> None:
    assert {s.value for s in S} == set(sm.load_copy()["status"])


def test_terminal_statuses() -> None:
    assert sm.TERMINAL == {S.DISBURSED, S.REJECTED, S.CANCELLED, S.EXPIRED, S.OFFER_DECLINED}


def reachable(start: S, edges: list[tuple[S, S]]) -> set[S]:
    seen, stack = {start}, [start]
    while stack:
        cur = stack.pop()
        for src, dst in edges:
            if src == cur and dst not in seen:
                seen.add(dst)
                stack.append(dst)
    return seen


def test_every_status_reachable_from_draft() -> None:
    assert reachable(S.DRAFT, list(sm.EDGES)) == set(S)


def test_no_dead_ends() -> None:
    """Из любого статуса можно дойти до финального — заявка не застрянет навсегда."""
    for status in S:
        assert reachable(status, list(sm.EDGES)) & sm.TERMINAL, status


def test_no_duplicate_edges() -> None:
    assert len(sm.EDGES) == len(sm.TRANSITIONS)


@pytest.mark.parametrize("src,dst", list(itertools.product(S, S)))
def test_check_matches_table_for_every_pair(src: S, dst: S) -> None:
    """Исчерпывающе: каждый переход разрешён ровно тем участникам, что указаны в таблице."""
    edge = sm.EDGES.get((src, dst))
    for actor in ActorType:
        if edge is None:
            with pytest.raises(sm.TransitionForbidden):
                sm.check(src, dst, actor)
        elif actor in edge.actors:
            assert sm.check(src, dst, actor) is edge
        else:
            with pytest.raises(sm.ActorNotAllowed):
                sm.check(src, dst, actor)


def test_ts07_4_draft_to_approved_forbidden() -> None:
    with pytest.raises(sm.TransitionForbidden) as exc:
        sm.check(S.DRAFT, S.APPROVED, ActorType.UNDERWRITER)
    assert exc.value.code == "TRANSITION_FORBIDDEN"


def test_ts07_5_client_cannot_approve() -> None:
    with pytest.raises(sm.ActorNotAllowed) as exc:
        sm.check(S.MANUAL_REVIEW, S.APPROVED, ActorType.CLIENT)
    assert exc.value.code == "FORBIDDEN"


@pytest.mark.parametrize(
    "status,actions",
    [
        (S.DRAFT, ["EDIT", "SUBMIT", "CANCEL"]),
        (S.INFO_REQUESTED, ["CANCEL", "ANSWER_INFO_REQUEST"]),
        (S.COUNTER_OFFER, ["ACCEPT_OFFER", "DECLINE_OFFERS"]),
        (S.SIGNING, ["CANCEL", "SIGN"]),
        (S.SCORING, []),
        (S.DISBURSED, []),
    ],
)
def test_client_actions(status: S, actions: list[str]) -> None:
    assert sm.client_actions(status) == actions


def test_client_actions_are_backed_by_client_transitions() -> None:
    """Кнопка у клиента есть только там, где таблица пускает клиента дальше."""
    client_sources = {t.src for t in sm.TRANSITIONS if ActorType.CLIENT in t.actors}
    for action, statuses in sm.CLIENT_ACTIONS.items():
        if action == "EDIT":
            continue  # редактирование черновика не меняет статус
        assert set(statuses) <= client_sources, action


def test_docs_up_to_date() -> None:
    """docs/state-machine.md сгенерирован из текущей таблицы. Упал — запусти python -m app.state_machine."""
    assert sm.DOC_PATH.read_text(encoding="utf-8") == sm.render_markdown(sm.load_copy())


# --- transition() на БД ----------------------------------------------------------------------


@pytest.fixture
def session(migrated_engine: Engine):
    with Session(migrated_engine) as session:
        yield session


def new_application(session: Session) -> Application:
    user = User(
        login=f"client.{uuid.uuid4().hex[:6]}", full_name="Тест", role=UserRole.CLIENT, org_inn="9909000011"
    )
    session.add(user)
    session.flush()
    app = Application(
        number=f"CR-2026-{uuid.uuid4().int % 10**6:06d}", org_inn=user.org_inn, created_by=user.id
    )
    session.add(app)
    sm.start(session, app, CLIENT)
    session.commit()
    return app


def count(session: Session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_green_path_full_history(session: Session) -> None:
    app = new_application(session)
    for to, actor in GREEN_PATH:
        sm.transition(session, app, to, actor, expected_version=app.version)
        session.commit()

    history = session.scalars(select(StatusHistory).order_by(StatusHistory.id)).all()
    # TS-01 шаг 10: 12 записей от создания черновика до выдачи.
    assert len(history) == 12
    assert [h.to_status for h in history] == [S.DRAFT, *(to for to, _ in GREEN_PATH)]
    assert [h.from_status for h in history] == [None, *(h.to_status for h in history[:-1])]
    assert all(h.correlation_id and h.actor_type for h in history)
    assert app.status == S.DISBURSED
    assert app.version == 12
    assert app.submitted_at is not None

    events = session.scalars(select(OutboxEvent).order_by(OutboxEvent.id)).all()
    assert [e.payload["to"] for e in events] == [h.to_status for h in history]
    assert events[-1].payload["version"] == 12
    assert all(e.event_type == sm.EVENT_STATUS_CHANGED and e.processed_at is None for e in events)
    assert count(session, AuditLog) == 12


def test_manual_decision_records_underwriter_and_comment(session: Session) -> None:
    app = new_application(session)
    for to in (S.SUBMITTED, S.VALIDATING, S.ENRICHING, S.SCORING, S.DECISION, S.MANUAL_REVIEW):
        sm.transition(session, app, to, CLIENT if to == S.SUBMITTED else SYSTEM)
    sm.transition(session, app, S.APPROVED, UW, comment="Залог покрывает сумму")
    session.commit()

    last = session.scalars(select(StatusHistory).order_by(StatusHistory.id.desc())).first()
    assert (last.actor_type, last.actor_id, last.comment) == (
        ActorType.UNDERWRITER,
        UW.id,
        "Залог покрывает сумму",
    )


def test_stale_expected_version_conflicts_and_writes_nothing(session: Session) -> None:
    app = new_application(session)
    before = count(session, StatusHistory)

    with pytest.raises(sm.VersionConflict):
        sm.transition(session, app, S.SUBMITTED, CLIENT, expected_version=app.version - 1 or 99)
    session.rollback()

    assert app.status == S.DRAFT
    assert count(session, StatusHistory) == before
    assert count(session, OutboxEvent) == before


def test_forbidden_transition_changes_nothing(session: Session) -> None:
    app = new_application(session)
    with pytest.raises(sm.TransitionForbidden):
        sm.transition(session, app, S.APPROVED, SYSTEM)
    assert app.status == S.DRAFT
    assert count(session, StatusHistory) == 1


def test_concurrent_update_conflicts(migrated_engine: Engine) -> None:
    """Два процесса прочитали одну версию: второй коммит получает VersionConflict, а не тихую перезапись."""
    with Session(migrated_engine) as s:
        app_id = new_application(s).id

    with Session(migrated_engine) as first, Session(migrated_engine) as second:
        a1, a2 = first.get(Application, app_id), second.get(Application, app_id)
        sm.transition(first, a1, S.SUBMITTED, CLIENT)
        first.commit()
        with pytest.raises(sm.VersionConflict):
            sm.transition(second, a2, S.CANCELLED, CLIENT)


def test_context_and_timer_reset_on_next_transition(session: Session) -> None:
    app = new_application(session)
    due = datetime(2026, 10, 26, 12, 0, tzinfo=UTC)
    for to in (S.SUBMITTED, S.VALIDATING):
        sm.transition(session, app, to, CLIENT if to == S.SUBMITTED else SYSTEM)
    sm.transition(
        session,
        app,
        S.INFO_REQUESTED,
        SYSTEM,
        reason="TURNOVER_MISMATCH",
        context={"what": ["BANK_STATEMENT_6M"], "due_date": due.isoformat()},
        next_action_at=due,
    )
    session.commit()
    assert app.status_context["what"] == ["BANK_STATEMENT_6M"]
    assert app.next_action_at is not None

    sm.transition(session, app, S.VALIDATING, CLIENT)
    session.commit()
    assert app.status_context == {}
    assert app.next_action_at is None


def test_correlation_id_propagates(session: Session) -> None:
    set_correlation_id("req-42")
    try:
        app = new_application(session)
        sm.transition(session, app, S.SUBMITTED, CLIENT)
        session.commit()
    finally:
        set_correlation_id(None)

    assert {h.correlation_id for h in session.scalars(select(StatusHistory))} == {"req-42"}
    assert {e.correlation_id for e in session.scalars(select(OutboxEvent))} == {"req-42"}
    assert {a.correlation_id for a in session.scalars(select(AuditLog))} == {"req-42"}
