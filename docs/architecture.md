# Архитектура

C4: контекст и контейнеры, путь заявки через контейнеры, отказоустойчивость и развёртывание. Владелец — Platform.
Модель данных — [data-model.md](data-model.md), статусы — [state-machine.md](state-machine.md),
события — [events.md](events.md), решения бэкенда — [backend-decisions.md](backend-decisions.md).

Стиль — модульный монолит: api и worker собираются из одного образа и делят модули `app/` и пакет `risk/`.
Границы модулей (заявки, обогащение, скоринг, решение, аудит, вход) — будущие границы сервисов.

## 1. Контекст

```mermaid
flowchart TB
    client["👤 Предприниматель<br/>руководитель, бухгалтер, уполномоченный<br/><i>подбирает кредит, подаёт заявку, подписывает</i>"]
    uw["👤 Андеррайтер<br/><i>разбирает ручные заявки, дозапрашивает, решает</i>"]
    admin["👤 Администратор политики<br/><i>меняет ставки и пороги без релиза</i>"]

    system["<b>Умный кредитный кабинет</b><br/>кабинеты клиента и сотрудника,<br/>кредитный конвейер, скоринг и решение"]

    subgraph ext["Внешние системы — смоделированы сервисом mocks"]
        direction LR
        gov["ЕГРЮЛ/ЕГРИП, «Прозрачный бизнес»,<br/>ФССП, КАД, ЕФРСБ"]
        bki["Бюро кредитных историй<br/><i>только с согласием</i>"]
        bank["Внутренние системы банка<br/>стоп-лист, обороты по счёту,<br/>анализ выписки, АБС (выдача)"]
    end

    client -- "HTTPS, браузер" --> system
    uw -- "HTTPS, браузер" --> system
    admin -- "HTTPS, браузер" --> system
    system -- "HTTP/JSON" --> gov
    system -- "HTTP/JSON" --> bki
    system -- "HTTP/JSON" --> bank
```

Весь сценарий проходит внутри продукта: без почты, SMS и мессенджеров, подписание — кодом в интерфейсе (ТЗ, ограничение 05).
Реальных интеграций нет (ограничение 02): контракты источников упрощены, ответы детерминированы по ИНН из
[`data/personas.yaml`](../data/personas.yaml) — список в [THIRD_PARTY_NOTICES](../THIRD_PARTY_NOTICES.md).

## 2. Контейнеры

```mermaid
flowchart TB
    browser["👤 Браузер<br/>клиент · андеррайтер · админ"]

    subgraph stand["docker compose"]
        caddy["<b>caddy</b><br/>Caddy 2.10<br/><i>HTTPS, только на стенде</i>"]
        frontend["<b>frontend</b><br/>React 19 + Ant Design, nginx<br/><i>SPA обоих кабинетов, прокси /api, SSE</i>"]
        api["<b>api</b><br/>Python 3.12, FastAPI<br/><i>REST + SSE, state machine, RBAC,<br/>аудит, идемпотентность</i>"]
        worker["<b>worker</b> × N<br/>тот же образ<br/><i>outbox → конвейер: обогащение,<br/>скоринг, решение, выдача; таймеры</i>"]
        risk["пакет <b>risk/</b><br/><i>признаки, scorecard,<br/>движок решения, политика</i>"]
        migrate["<b>migrate</b><br/>Alembic + сид<br/><i>один раз до api и worker</i>"]
        db[("<b>postgres</b> 16<br/>заявки, status_history,<br/>audit_log, outbox_event,<br/>external_checks, политики")]
        mocks["<b>mocks</b><br/>FastAPI<br/><i>8 источников + АБС,<br/>хаос-режим /admin/chaos</i>"]
    end

    browser -- "HTTPS :443 (стенд)" --> caddy
    browser -.->|"HTTP :3000 (локально)"| frontend
    caddy --> frontend
    frontend -- "/api/* → REST, SSE" --> api
    api -- "SQL: переход + история + аудит +<br/>событие outbox — одна транзакция" --> db
    api -- "ЕГРЮЛ: автозаполнение по ИНН" --> mocks
    worker -- "SELECT … FOR UPDATE SKIP LOCKED" --> db
    worker -- "параллельно, таймауты, ретраи,<br/>circuit breaker, кэш" --> mocks
    worker -.->|"вызов в процессе"| risk
    api -.->|"калькулятор, ставки"| risk
    migrate --> db
```

| Контейнер | Ответственность | Масштабирование |
|---|---|---|
| frontend | Раздаёт сборку SPA, проксирует `/api` без буферизации SSE | Статика, без состояния |
| api | Команды над заявкой через state machine, чтение, SSE по `status_history`, вход по JWT | Без состояния: SSE читает БД, а не память процесса |
| worker | Вычитывает outbox, двигает заявку по автоматическим шагам, обрабатывает таймеры (`next_action_at`) | `docker compose up --scale worker=2`: `SKIP LOCKED` не даёт двум воркерам взять одно событие |
| postgres | Единственное хранилище: состояние, история, аудит, очередь событий | Вертикально; реплики чтения — при росте |
| mocks | Смоделированные внешние системы с задержкой 0,2–1,5 с и управляемыми сбоями | — |
| migrate | Миграции и идемпотентный сид до старта api и worker — не гоняются параллельно при `--scale` | — |

## 3. Путь заявки через контейнеры

Скоринг и решение — разные шаги (ТЗ, стр. 14): `risk.score()` оценивает риск заёмщика, `risk.decide()` по рейтингу,
продукту, сумме и политике выбирает исход — одобрение, контрпредложение, дозапрос, ручная проверка или отказ.

```mermaid
sequenceDiagram
    autonumber
    actor C as Клиент
    participant F as frontend
    participant A as api
    participant DB as postgres
    participant W as worker
    participant M as mocks
    C->>F: «Отправить заявку»
    F->>A: POST /applications/{id}/submit (Idempotency-Key)
    A->>DB: DRAFT→SUBMITTED + status_history + audit_log + outbox_event
    A-->>F: 200 SUBMITTED
    F->>A: GET /applications/{id}/events (SSE)
    W->>DB: забрать событие (SKIP LOCKED, аренда 2 мин)
    W->>DB: VALIDATING → ENRICHING
    par 8 источников параллельно
        W->>M: ЕГРЮЛ, ПБ, БКИ, ФССП, КАД, ЕФРСБ, стоп-лист, обороты
    end
    alt все ответили
        W->>DB: ответы в external_checks → SCORING
        W->>W: risk.score() — балл, рейтинг A–E, PD, вклад факторов
        W->>DB: снимок признаков и балл → DECISION
        W->>W: risk.decide() — исход по продукту и политике
        W->>DB: APPROVED / COUNTER_OFFER / INFO_REQUESTED / MANUAL_REVIEW / REJECTED
    else источник недоступен
        W->>DB: ENRICHMENT_PENDING, повтор через 30 с, дольше 30 мин — MANUAL_REVIEW
    end
    A->>DB: новые строки status_history (раз в секунду)
    A-->>F: событие application.status_changed на каждый переход
    F-->>C: статус обновляется без перезагрузки
```

После одобрения тем же путём идут оферта, подписание кодом, договор и выдача через мок АБС (`Idempotency-Key` = id заявки).

## 4. Отказоустойчивость

| Сбой | Что происходит | Где |
|---|---|---|
| Источник отвечает 5xx или не отвечает | Таймаут 5 с, 3 попытки с экспоненциальной задержкой и джиттером; 4xx не повторяются | `app/pipeline/sources.py` |
| Источник лежит долго | Circuit breaker: после 3 сбоев подряд запросы не идут 20 с — ошибка сразу, без ожидания таймаутов; затем один пробный запрос. Состояние видно в карточке андеррайтера | `app/pipeline/resilience.py` |
| Заявка не может получить данные | `ENRICHMENT_PENDING`, клиент видит «ждём ответ источника», повтор по таймеру; через 30 минут — ручная проверка. Запрашиваются только источники без успешного ответа | `app/pipeline/run.py` |
| Повторные запросы справочников | Кэш ответов по ИНН на 5 минут (кроме БКИ — отчёт по согласию конкретной заявки) | `app/pipeline/resilience.py` |
| Воркер упал посреди шага | Событие вернётся в очередь после аренды (at-least-once); шаги идемпотентны | `app/worker.py` |
| Двойной клик, повтор запроса | `Idempotency-Key`: повтор возвращает сохранённый ответ; оптимистическая блокировка `version` → 409 | `app/idempotency.py`, `app/state_machine.py` |
| АБС не ответила при выдаче | `DISBURSEMENT_FAILED`, повтор с тем же ключом идемпотентности — второй кредит не создаётся | `app/pipeline/run.py` |
| Контейнер не поднялся | Healthcheck у postgres, mocks, api, worker и frontend, `depends_on: service_healthy`, миграции до старта api и worker | `docker-compose.yml` |

Проверить вживую — хаос-режим моков: `make chaos-bki-down`, подать заявку, `make chaos-off` (сценарий TS-06).

## 5. Наблюдаемость

Профиль `observability` (`make up-obs`): Prometheus опрашивает api и все реплики worker каждые 5 с,
Grafana загружает дашборд «Кредитный конвейер» из [`deploy/observability/`](../deploy/observability/) при старте.

| Метрика | Откуда | Что показывает |
|---|---|---|
| `credit_applications{status}`, `credit_decisions{outcome,decided_by}` | api, запрос к БД при опросе | Заявки по статусам, решения автоматические и ручные — одинаково при любом числе воркеров |
| `credit_outbox_pending`, `credit_outbox_oldest_pending_seconds` | api, БД | Очередь конвейера: растёт возраст — воркеры не успевают |
| `credit_source_requests_total{source,outcome}` | worker | Исходы обращений: ok, cache, error, short_circuit (breaker отсёк запрос), not_found, rejected |
| `credit_source_circuit_breaker_state{source}` | worker | 0 CLOSED, 1 HALF_OPEN, 2 OPEN |
| `credit_source_request_seconds`, `credit_pipeline_step_seconds` | worker | Время источников с ретраями и шагов конвейера |
| `credit_http_requests_total`, `credit_http_request_seconds` | api | Запросы и время ответа по шаблону роута, без id заявок |

Воркеры Prometheus находит через DNS Docker, поэтому `--scale worker=2` появляется на дашборде само.
`/metrics` api наружу не отдаётся: nginx отвечает 404 на `/api/metrics`.

**Логи** api, worker, migrate и mocks — JSON, строка на событие, с `correlation_id`. Id приходит от фронта
в `X-Correlation-Id` (или создаётся api), идёт с заявкой в историю, аудит и outbox, воркер продолжает его,
а `HttpSources` передаёт его в заголовке во внешние сервисы. Поэтому `make trace CID=<id>` собирает путь
одной заявки через все сервисы: запрос клиента → переходы статусов → 8 запросов к источникам → решение.

```
09:53:41.839 api    CR-2026-000052 DRAFT → SUBMITTED
09:53:42.352 worker CR-2026-000052 VALIDATING → ENRICHING
09:53:42.830 mocks  GET /pb/7715••••••08 200
09:53:44.026 worker CR-2026-000052 DECISION → COUNTER_OFFER
```

ИНН, ОГРН и ОГРНИП в путях запросов маскируются (`7715••••••08`): у ИП это персональные данные.
Токен из `?access_token=` SSE в лог не попадает — пишется путь без query. Строки healthcheck'ов и опроса
Prometheus не пишутся. `LOG_FORMAT=text` — обычный текст для локальной разработки.

## 6. Развёртывание

| | Локально | Публичный стенд |
|---|---|---|
| Запуск | `cp .env.example .env && docker compose up -d --build --wait` | `make deploy HOST=deploy@<IP>` — [deploy/README.md](../deploy/README.md) |
| Вход | http://localhost:3000 | `https://<IP>.sslip.io`, сертификат Let's Encrypt |
| Наружу | порты из `.env` | только Caddy 80/443; api и моки — на localhost ВМ, хаос по SSH |
| Секреты | демо-значения из `.env.example` | `JWT_SECRET` и пароль БД генерируются на ВМ |

Те же образы переносятся в Kubernetes без изменений кода: api и frontend — Deployment за Ingress, worker —
Deployment с числом реплик по длине очереди, migrate — Job перед выкаткой, postgres — управляемая БД.

## Ограничения

- Circuit breaker и кэш живут в памяти процесса: у каждой реплики свои. Общее состояние — Redis, когда понадобится.
- Outbox на таблице PostgreSQL — без брокера; Kafka или RabbitMQ встают за тем же контрактом [events.md](events.md).
- Вход — JWT внутри API; переход на OIDC (Keycloak) меняет только проверку токена — [backend-decisions.md](backend-decisions.md), п. 5.
