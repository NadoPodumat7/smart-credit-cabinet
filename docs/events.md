# События outbox

Контракт Platform + Backend Core, срок — пт 23.10, 12:00.
Потребители: воркер, SSE, фронтенд.

Событие пишется в таблицу `outbox_event` в той же транзакции, что и смена статуса заявки.

| Событие | Когда | Полезная нагрузка |
|---|---|---|
| `application.status_changed` | Любой переход state machine | `application_id`, `from`, `to`, `reason`, `correlation_id`, `occurred_at` |

<!-- Дополнить к пятнице. -->
