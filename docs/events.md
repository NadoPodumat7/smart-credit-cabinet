# События outbox

Контракт Platform + Backend Core, срок — пт 23.10, 12:00.
Потребители: воркер, SSE, фронтенд.

Событие пишется в таблицу `outbox_event` в той же транзакции, что и смена статуса заявки
(`app.state_machine.transition()`), поэтому событие есть тогда и только тогда, когда переход закоммичен.

| Событие | Когда | Полезная нагрузка |
|---|---|---|
| `application.status_changed` | Любой переход state machine, включая создание черновика (`from: null`) | `application_id`, `from`, `to`, `reason`, `actor_type`, `version`, `correlation_id`, `occurred_at` |

Отдельных событий «решение принято» или «дозапрос создан» нет: это видно по переходу
(`to: APPROVED`, `to: INFO_REQUESTED`), детали — в API заявки.

## Доставка

- Воркер забирает события `SELECT … FROM outbox_event WHERE processed_at IS NULL AND available_at <= now()
  ORDER BY id FOR UPDATE SKIP LOCKED LIMIT n` — несколько воркеров не берут одно событие.
- Доставка at-least-once: после сбоя событие может прийти повторно. Обработчики идемпотентны —
  `run_pipeline(application_id)` продвигает заявку из её текущего статуса и ничего не делает,
  если шаг уже выполнен.
- Ошибка обработчика: `attempts += 1`, `last_error`, `available_at` = сейчас + backoff.
- Таймеры (истечение дозапроса и оферты, повтор обогащения и выдачи) — не события, а поле
  `applications.next_action_at`, которое воркер проверяет тем же `SKIP LOCKED`.

## SSE

`GET /applications/{id}/events` читает новые строки `status_history` (id строки — `Last-Event-ID`),
а не outbox: outbox вычитывает воркер, а история доступна любой реплике API.
