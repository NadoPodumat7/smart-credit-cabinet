# State machine заявки

<!-- Файл сгенерирован: cd backend && uv run python -m app.state_machine. Руками не править. -->

Источник правды — таблица `TRANSITIONS` в [`backend/app/state_machine.py`](../backend/app/state_machine.py).
Любой другой переход API отклоняет с `409 TRANSITION_FORBIDDEN`, переход не той роли — с `403`.
Каждый переход в одной транзакции пишет `status_history`, `audit_log` и событие
`application.status_changed` в `outbox_event` ([docs/events.md](events.md)).

```mermaid
stateDiagram-v2
  [*] --> DRAFT
  DRAFT --> SUBMITTED
  DRAFT --> CANCELLED
  DRAFT --> EXPIRED
  SUBMITTED --> VALIDATING
  VALIDATING --> ENRICHING
  VALIDATING --> INFO_REQUESTED
  VALIDATING --> REJECTED
  INFO_REQUESTED --> VALIDATING
  INFO_REQUESTED --> MANUAL_REVIEW
  INFO_REQUESTED --> CANCELLED
  INFO_REQUESTED --> EXPIRED
  ENRICHING --> SCORING
  ENRICHING --> DECISION
  ENRICHING --> ENRICHMENT_PENDING
  ENRICHMENT_PENDING --> ENRICHING
  ENRICHMENT_PENDING --> MANUAL_REVIEW
  SCORING --> DECISION
  DECISION --> APPROVED
  DECISION --> COUNTER_OFFER
  DECISION --> REJECTED
  DECISION --> INFO_REQUESTED
  DECISION --> MANUAL_REVIEW
  MANUAL_REVIEW --> APPROVED
  MANUAL_REVIEW --> COUNTER_OFFER
  MANUAL_REVIEW --> REJECTED
  MANUAL_REVIEW --> INFO_REQUESTED
  APPROVED --> OFFER_ACCEPTED
  APPROVED --> OFFER_DECLINED
  APPROVED --> EXPIRED
  COUNTER_OFFER --> OFFER_ACCEPTED
  COUNTER_OFFER --> OFFER_DECLINED
  COUNTER_OFFER --> EXPIRED
  OFFER_ACCEPTED --> SIGNING
  SIGNING --> SIGNED
  SIGNING --> CANCELLED
  SIGNING --> EXPIRED
  SIGNED --> DISBURSING
  DISBURSING --> DISBURSED
  DISBURSING --> DISBURSEMENT_FAILED
  DISBURSEMENT_FAILED --> DISBURSING
  DISBURSED --> [*]
  REJECTED --> [*]
  CANCELLED --> [*]
  EXPIRED --> [*]
  OFFER_DECLINED --> [*]
```

## Статусы

| Статус | Клиент видит | Сотрудник видит | Финальный |
|---|---|---|---|
| `DRAFT` | Черновик | Черновик |  |
| `SUBMITTED` | Заявка принята | Подана |  |
| `VALIDATING` | Проверяем данные | Валидация |  |
| `INFO_REQUESTED` | Нужна информация | Дозапрос |  |
| `ENRICHING` | Получаем сведения о компании | Обогащение |  |
| `ENRICHMENT_PENDING` | Ждём ответ внешнего источника | Ожидание источника |  |
| `SCORING` | Оцениваем заявку | Скоринг |  |
| `DECISION` | Готовим решение | Решение |  |
| `MANUAL_REVIEW` | Заявку изучает специалист | Ручная проверка |  |
| `APPROVED` | Одобрено | Одобрена |  |
| `COUNTER_OFFER` | Предлагаем другие условия | Контрпредложение |  |
| `OFFER_ACCEPTED` | Готовим документы | Оферта принята |  |
| `SIGNING` | Подпишите договор | Подписание |  |
| `SIGNED` | Договор подписан | Подписана |  |
| `DISBURSING` | Перечисляем деньги | Выдача |  |
| `DISBURSEMENT_FAILED` | Задержка перечисления | Ошибка выдачи |  |
| `DISBURSED` | Деньги перечислены | Выдана | да |
| `REJECTED` | Сейчас не можем выдать кредит | Отказ | да |
| `CANCELLED` | Заявка отменена | Отменена | да |
| `EXPIRED` | Срок истёк | Истекла | да |
| `OFFER_DECLINED` | Вы отказались от предложения | Оферта отклонена | да |

## Переходы

| Из | В | Кто | Когда |
|---|---|---|---|
| `DRAFT` | `SUBMITTED` | клиент | Клиент отправил заявку |
| `DRAFT` | `CANCELLED` | клиент | Клиент отменил черновик |
| `DRAFT` | `EXPIRED` | конвейер | Черновик не трогали 30 дней |
| `SUBMITTED` | `VALIDATING` | конвейер | Конвейер начал проверку |
| `VALIDATING` | `ENRICHING` | конвейер | Анкета полная и корректная |
| `VALIDATING` | `INFO_REQUESTED` | конвейер | Не хватает данных или документов |
| `VALIDATING` | `REJECTED` | конвейер | Продукт недоступен по формальным условиям |
| `INFO_REQUESTED` | `VALIDATING` | клиент | Клиент ответил на дозапрос конвейера |
| `INFO_REQUESTED` | `MANUAL_REVIEW` | клиент | Клиент ответил на дозапрос андеррайтера |
| `INFO_REQUESTED` | `CANCELLED` | клиент | Клиент отменил заявку |
| `INFO_REQUESTED` | `EXPIRED` | конвейер | Срок ответа на дозапрос истёк |
| `ENRICHING` | `SCORING` | конвейер | Все источники ответили |
| `ENRICHING` | `DECISION` | конвейер | Найден стоп-фактор, скоринг не нужен |
| `ENRICHING` | `ENRICHMENT_PENDING` | конвейер | Источник недоступен после ретраев |
| `ENRICHMENT_PENDING` | `ENRICHING` | конвейер | Повтор запроса к источнику |
| `ENRICHMENT_PENDING` | `MANUAL_REVIEW` | конвейер | Источник не ответил за 30 минут |
| `SCORING` | `DECISION` | конвейер | Скоринг посчитан |
| `DECISION` | `APPROVED` | конвейер | Автоодобрение |
| `DECISION` | `COUNTER_OFFER` | конвейер | Автоматическое контрпредложение |
| `DECISION` | `REJECTED` | конвейер | Автоотказ |
| `DECISION` | `INFO_REQUESTED` | конвейер | Движку нужна дополнительная информация |
| `DECISION` | `MANUAL_REVIEW` | конвейер | Нужно решение специалиста |
| `MANUAL_REVIEW` | `APPROVED` | андеррайтер | Андеррайтер одобрил |
| `MANUAL_REVIEW` | `COUNTER_OFFER` | андеррайтер | Андеррайтер предложил другие условия |
| `MANUAL_REVIEW` | `REJECTED` | андеррайтер | Андеррайтер отказал |
| `MANUAL_REVIEW` | `INFO_REQUESTED` | андеррайтер | Андеррайтер запросил информацию |
| `APPROVED` | `OFFER_ACCEPTED` | клиент | Клиент принял предложение |
| `APPROVED` | `OFFER_DECLINED` | клиент | Клиент отказался |
| `APPROVED` | `EXPIRED` | конвейер | Предложение истекло |
| `COUNTER_OFFER` | `OFFER_ACCEPTED` | клиент | Клиент выбрал вариант |
| `COUNTER_OFFER` | `OFFER_DECLINED` | клиент | Клиент отказался |
| `COUNTER_OFFER` | `EXPIRED` | конвейер | Предложение истекло |
| `OFFER_ACCEPTED` | `SIGNING` | конвейер | Договор сформирован |
| `SIGNING` | `SIGNED` | клиент | Клиент подписал кодом |
| `SIGNING` | `CANCELLED` | клиент | Клиент передумал до подписания |
| `SIGNING` | `EXPIRED` | конвейер | Договор не подписан в срок |
| `SIGNED` | `DISBURSING` | конвейер | Отправили выдачу в АБС |
| `DISBURSING` | `DISBURSED` | конвейер | АБС подтвердила выдачу |
| `DISBURSING` | `DISBURSEMENT_FAILED` | конвейер | АБС ответила ошибкой |
| `DISBURSEMENT_FAILED` | `DISBURSING` | конвейер | Повтор выдачи с тем же ключом идемпотентности |

## Действия клиента

`available_actions` в ответе API: действие доступно в статусах.

- `EDIT` — `DRAFT`
- `SUBMIT` — `DRAFT`
- `CANCEL` — `DRAFT`, `INFO_REQUESTED`, `SIGNING`
- `ANSWER_INFO_REQUEST` — `INFO_REQUESTED`
- `ACCEPT_OFFER` — `APPROVED`, `COUNTER_OFFER`
- `DECLINE_OFFERS` — `APPROVED`, `COUNTER_OFFER`
- `SIGN` — `SIGNING`
