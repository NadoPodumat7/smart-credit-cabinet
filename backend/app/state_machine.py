"""State machine заявки — единственный способ сменить статус.

TRANSITIONS — единый источник правды: по нему проверяются переходы, считаются доступные
клиенту действия и генерируется docs/state-machine.md (python -m app.state_machine).
Тест test_state_machine падает, если диаграмма в docs разошлась с кодом.

transition() в транзакции вызывающего кода:
- проверяет ожидаемую версию заявки (устарела → VersionConflict, HTTP 409);
- проверяет, что ребро есть в таблице (нет → TransitionForbidden, HTTP 409)
  и что этот тип участника может по нему пройти (нет → ActorNotAllowed, HTTP 403);
- меняет статус и пишет StatusHistory, AuditLog и событие outbox — всё или ничего.
"""

import json
import logging
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app import audit
from app.context import get_correlation_id
from app.models import ActorType, Application, OutboxEvent, StatusHistory, utcnow
from app.models import ApplicationStatus as S

log = logging.getLogger("state_machine")

CLIENT, UNDERWRITER, SYSTEM = ActorType.CLIENT, ActorType.UNDERWRITER, ActorType.SYSTEM

EVENT_STATUS_CHANGED = "application.status_changed"


@dataclass(frozen=True)
class Transition:
    src: S
    dst: S
    actors: frozenset[ActorType]
    # Что происходит — для docs/state-machine.md.
    why: str


def _t(src: S, dst: S, *actors: ActorType, why: str) -> Transition:
    return Transition(src, dst, frozenset(actors), why)


TRANSITIONS: tuple[Transition, ...] = (
    # Подача
    _t(S.DRAFT, S.SUBMITTED, CLIENT, why="Клиент отправил заявку"),
    _t(S.DRAFT, S.CANCELLED, CLIENT, why="Клиент отменил черновик"),
    _t(S.DRAFT, S.EXPIRED, SYSTEM, why="Черновик не трогали 30 дней"),
    _t(S.SUBMITTED, S.VALIDATING, SYSTEM, why="Конвейер начал проверку"),
    # Валидация и дозапрос при приёме
    _t(S.VALIDATING, S.ENRICHING, SYSTEM, why="Анкета полная и корректная"),
    _t(S.VALIDATING, S.INFO_REQUESTED, SYSTEM, why="Не хватает данных или документов"),
    _t(S.VALIDATING, S.REJECTED, SYSTEM, why="Продукт недоступен по формальным условиям"),
    _t(S.INFO_REQUESTED, S.VALIDATING, CLIENT, why="Клиент ответил на дозапрос конвейера"),
    _t(S.INFO_REQUESTED, S.MANUAL_REVIEW, CLIENT, why="Клиент ответил на дозапрос андеррайтера"),
    _t(S.INFO_REQUESTED, S.CANCELLED, CLIENT, why="Клиент отменил заявку"),
    _t(S.INFO_REQUESTED, S.EXPIRED, SYSTEM, why="Срок ответа на дозапрос истёк"),
    # Обогащение
    _t(S.ENRICHING, S.SCORING, SYSTEM, why="Все источники ответили"),
    _t(S.ENRICHING, S.DECISION, SYSTEM, why="Найден стоп-фактор, скоринг не нужен"),
    _t(S.ENRICHING, S.ENRICHMENT_PENDING, SYSTEM, why="Источник недоступен после ретраев"),
    _t(S.ENRICHMENT_PENDING, S.ENRICHING, SYSTEM, why="Повтор запроса к источнику"),
    _t(S.ENRICHMENT_PENDING, S.MANUAL_REVIEW, SYSTEM, why="Источник не ответил за 30 минут"),
    # Скоринг и решение
    _t(S.SCORING, S.DECISION, SYSTEM, why="Скоринг посчитан"),
    _t(S.DECISION, S.APPROVED, SYSTEM, why="Автоодобрение"),
    _t(S.DECISION, S.COUNTER_OFFER, SYSTEM, why="Автоматическое контрпредложение"),
    _t(S.DECISION, S.REJECTED, SYSTEM, why="Автоотказ"),
    _t(S.DECISION, S.INFO_REQUESTED, SYSTEM, why="Движку нужна дополнительная информация"),
    _t(S.DECISION, S.MANUAL_REVIEW, SYSTEM, why="Нужно решение специалиста"),
    _t(S.MANUAL_REVIEW, S.APPROVED, UNDERWRITER, why="Андеррайтер одобрил"),
    _t(S.MANUAL_REVIEW, S.COUNTER_OFFER, UNDERWRITER, why="Андеррайтер предложил другие условия"),
    _t(S.MANUAL_REVIEW, S.REJECTED, UNDERWRITER, why="Андеррайтер отказал"),
    _t(S.MANUAL_REVIEW, S.INFO_REQUESTED, UNDERWRITER, why="Андеррайтер запросил информацию"),
    # Оферта
    _t(S.APPROVED, S.OFFER_ACCEPTED, CLIENT, why="Клиент принял предложение"),
    _t(S.APPROVED, S.OFFER_DECLINED, CLIENT, why="Клиент отказался"),
    _t(S.APPROVED, S.EXPIRED, SYSTEM, why="Предложение истекло"),
    _t(S.COUNTER_OFFER, S.OFFER_ACCEPTED, CLIENT, why="Клиент выбрал вариант"),
    _t(S.COUNTER_OFFER, S.OFFER_DECLINED, CLIENT, why="Клиент отказался"),
    _t(S.COUNTER_OFFER, S.EXPIRED, SYSTEM, why="Предложение истекло"),
    # Договор и выдача
    _t(S.OFFER_ACCEPTED, S.SIGNING, SYSTEM, why="Договор сформирован"),
    _t(S.SIGNING, S.SIGNED, CLIENT, why="Клиент подписал кодом"),
    _t(S.SIGNING, S.CANCELLED, CLIENT, why="Клиент передумал до подписания"),
    _t(S.SIGNING, S.EXPIRED, SYSTEM, why="Договор не подписан в срок"),
    _t(S.SIGNED, S.DISBURSING, SYSTEM, why="Отправили выдачу в АБС"),
    _t(S.DISBURSING, S.DISBURSED, SYSTEM, why="АБС подтвердила выдачу"),
    _t(S.DISBURSING, S.DISBURSEMENT_FAILED, SYSTEM, why="АБС ответила ошибкой"),
    _t(S.DISBURSEMENT_FAILED, S.DISBURSING, SYSTEM, why="Повтор выдачи с тем же ключом идемпотентности"),
)

EDGES: dict[tuple[S, S], Transition] = {(t.src, t.dst): t for t in TRANSITIONS}
TERMINAL: frozenset[S] = frozenset(s for s in S if not any(t.src == s for t in TRANSITIONS))

# Действия клиента для available_actions в API: (статус, куда ведёт действие).
CLIENT_ACTIONS: dict[str, tuple[S, ...]] = {
    "EDIT": (S.DRAFT,),
    "SUBMIT": (S.DRAFT,),
    "CANCEL": tuple(t.src for t in TRANSITIONS if t.dst == S.CANCELLED and CLIENT in t.actors),
    "ANSWER_INFO_REQUEST": (S.INFO_REQUESTED,),
    "ACCEPT_OFFER": (S.APPROVED, S.COUNTER_OFFER),
    "DECLINE_OFFERS": (S.APPROVED, S.COUNTER_OFFER),
    "SIGN": (S.SIGNING,),
}


class StateMachineError(Exception):
    """Базовая ошибка смены статуса; `code` совпадает с Problem.code в OpenAPI."""

    code = "TRANSITION_FORBIDDEN"


class TransitionForbidden(StateMachineError):
    code = "TRANSITION_FORBIDDEN"


class ActorNotAllowed(StateMachineError):
    code = "FORBIDDEN"


class VersionConflict(StateMachineError):
    code = "VERSION_CONFLICT"


@dataclass(frozen=True)
class Actor:
    type: ActorType
    id: uuid.UUID | None = None
    name: str | None = None

    @classmethod
    def system(cls, step: str = "pipeline") -> "Actor":
        return cls(ActorType.SYSTEM, None, step)


def check(src: S | str, dst: S | str, actor_type: ActorType) -> Transition:
    """Проверяет ребро и участника, не трогая БД."""
    src, dst = S(src), S(dst)
    edge = EDGES.get((src, dst))
    if edge is None:
        raise TransitionForbidden(f"Переход {src} → {dst} запрещён")
    if actor_type not in edge.actors:
        raise ActorNotAllowed(f"Переход {src} → {dst} недоступен для {actor_type}")
    return edge


def client_actions(status: S | str) -> list[str]:
    status = S(status)
    return [action for action, statuses in CLIENT_ACTIONS.items() if status in statuses]


def _event_payload(app: Application, history: StatusHistory) -> dict[str, Any]:
    return {
        "application_id": str(app.id),
        "from": history.from_status,
        "to": history.to_status,
        "reason": history.reason,
        "actor_type": history.actor_type,
        "version": app.version,
        "correlation_id": history.correlation_id,
        "occurred_at": history.occurred_at.isoformat(),
    }


def _record(
    session: Session,
    app: Application,
    src: S | None,
    actor: Actor,
    *,
    reason: str | None,
    comment: str | None,
    correlation_id: str,
) -> StatusHistory:
    history = StatusHistory(
        application_id=app.id,
        from_status=src,
        to_status=app.status,
        actor_type=actor.type,
        actor_id=actor.id,
        actor_name=actor.name,
        reason=reason,
        comment=comment,
        correlation_id=correlation_id,
        occurred_at=utcnow(),
    )
    session.add(history)
    audit.log(
        session,
        actor_type=actor.type,
        actor_id=actor.id,
        action="application.status_changed",
        entity_type="application",
        entity_id=str(app.id),
        before=None if src is None else {"status": src},
        after={"status": app.status, "version": app.version, "reason": reason},
        correlation_id=correlation_id,
    )
    session.add(
        OutboxEvent(
            event_type=EVENT_STATUS_CHANGED,
            aggregate_type="application",
            aggregate_id=str(app.id),
            payload=_event_payload(app, history),
            correlation_id=correlation_id,
        )
    )
    log.info(
        "%s %s → %s",
        app.number,
        src or "∅",
        app.status,
        extra={
            "application": app.number,
            "from": src,
            "to": app.status,
            "reason": reason,
            "actor": actor.type,
            "correlation_id": correlation_id,
        },
    )
    return history


def start(
    session: Session, app: Application, actor: Actor, *, correlation_id: str | None = None
) -> StatusHistory:
    """Первая запись истории для новой заявки (∅ → DRAFT). Заявку уже добавили в сессию."""
    # Дефолт колонки срабатывает только при flush, а проверить статус нужно до него.
    app.status = app.status or S.DRAFT
    if app.status != S.DRAFT:
        raise TransitionForbidden(f"Новая заявка должна быть в {S.DRAFT}, а не в {app.status}")
    session.flush()
    return _record(
        session,
        app,
        None,
        actor,
        reason=None,
        comment=None,
        correlation_id=correlation_id or get_correlation_id(),
    )


def transition(
    session: Session,
    app: Application,
    to: S | str,
    actor: Actor,
    *,
    expected_version: int | None = None,
    reason: str | None = None,
    comment: str | None = None,
    context: dict[str, Any] | None = None,
    next_action_at: datetime | None = None,
    correlation_id: str | None = None,
) -> StatusHistory:
    """Меняет статус заявки по таблице переходов. Коммитит вызывающий код."""
    if expected_version is not None and app.version != expected_version:
        raise VersionConflict(f"Ожидалась версия {expected_version}, текущая {app.version}")
    src = S(app.status)
    dst = check(src, to, actor.type).dst

    app.status = dst
    app.status_context = context or {}
    app.next_action_at = next_action_at
    if dst == S.SUBMITTED:
        app.submitted_at = utcnow()
    try:
        # UPDATE … WHERE version = :old — параллельное изменение даёт StaleDataError.
        session.flush()
    except StaleDataError as exc:
        raise VersionConflict("Заявку изменили параллельно, обновите её") from exc
    return _record(
        session,
        app,
        src,
        actor,
        reason=reason,
        comment=comment,
        correlation_id=correlation_id or get_correlation_id(),
    )


# --- Документация -----------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
DOC_PATH = REPO_ROOT / "docs" / "state-machine.md"
COPY_PATH = REPO_ROOT / "copy" / "ru.json"

ACTOR_LABEL = {CLIENT: "клиент", UNDERWRITER: "андеррайтер", SYSTEM: "конвейер", ActorType.ADMIN: "админ"}


def render_markdown(copy: dict[str, Any]) -> str:
    def actors(t: Transition) -> str:
        return ", ".join(ACTOR_LABEL[a] for a in ActorType if a in t.actors)

    lines = [
        "# State machine заявки",
        "",
        "<!-- Файл сгенерирован: cd backend && uv run python -m app.state_machine. Руками не править. -->",
        "",
        "Источник правды — таблица `TRANSITIONS` в "
        "[`backend/app/state_machine.py`](../backend/app/state_machine.py).",
        "Любой другой переход API отклоняет с `409 TRANSITION_FORBIDDEN`, переход не той роли — с `403`.",
        "Каждый переход в одной транзакции пишет `status_history`, `audit_log` и событие",
        "`application.status_changed` в `outbox_event` ([docs/events.md](events.md)).",
        "",
        "```mermaid",
        "stateDiagram-v2",
        f"  [*] --> {S.DRAFT}",
    ]
    lines += [f"  {t.src} --> {t.dst}" for t in TRANSITIONS]
    lines += [f"  {s} --> [*]" for s in S if s in TERMINAL]
    lines += [
        "```",
        "",
        "## Статусы",
        "",
        "| Статус | Клиент видит | Сотрудник видит | Финальный |",
        "|---|---|---|---|",
    ]
    for s in S:
        client = copy.get("status", {}).get(s, {}).get("title", "—")
        bank = copy.get("status_bank", {}).get(s, "—")
        lines.append(f"| `{s}` | {client} | {bank} | {'да' if s in TERMINAL else ''} |")
    lines += ["", "## Переходы", "", "| Из | В | Кто | Когда |", "|---|---|---|---|"]
    lines += [f"| `{t.src}` | `{t.dst}` | {actors(t)} | {t.why} |" for t in TRANSITIONS]
    lines += [
        "",
        "## Действия клиента",
        "",
        "`available_actions` в ответе API: действие доступно в статусах.",
        "",
    ]
    lines += [f"- `{a}` — {', '.join(f'`{s}`' for s in sts)}" for a, sts in CLIENT_ACTIONS.items()]
    return "\n".join(lines) + "\n"


def load_copy() -> dict[str, Any]:
    return json.loads(COPY_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    DOC_PATH.write_text(render_markdown(load_copy()), encoding="utf-8", newline="\n")
    print(f"written {DOC_PATH}", file=sys.stderr)
