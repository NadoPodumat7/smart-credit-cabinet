# Бэкенд: устройство и разработка

Владелец — Backend Core. Почему сделано именно так — [backend-decisions.md](backend-decisions.md).

## Модули

| Модуль | Что делает |
|---|---|
| `app/main.py` | FastAPI, middleware `X-Correlation-Id`, Swagger из `openapi.yaml` |
| `app/api/` | Тонкие роутеры: `catalog` (вход, профиль, продукты, компании), `applications` (кабинет клиента), `bank` (кабинет сотрудника), `admin` (политика), `events` (SSE) |
| `app/services/` | Бизнес-операции: `applications` (черновик, подача, дозапрос, оферта, подписание), `bank` (очередь, решение), `decisions` (оформление решения) |
| `app/state_machine.py` | Таблица переходов и `transition()` — единственный способ сменить статус |
| `app/pipeline/` | Конвейер: `run.py` (шаги и таймеры), `sources.py` (внешние источники), `risk.py` (адаптер к `risk/api.py` от Risk & AI) |
| `app/worker.py` | Воркер: outbox в аренду и таймеры `next_action_at` |
| `app/policy.py` | Версии кредитной политики |
| `app/security.py` | JWT, `require_role()`, права по ролям в организации, `mask_pd()` |
| `app/views.py` | Ответы API по схемам `openapi.yaml` |
| `app/audit.py`, `app/idempotency.py`, `app/errors.py`, `app/context.py` | Аудит, Idempotency-Key, problem+json, correlation-id |
| `app/models.py`, `migrations/` | ORM и миграции Alembic |
| `app/seed.py` | Идемпотентный сид: политика v1, продукты, учётки |

## Путь заявки

1. Клиент создаёт черновик, автосохраняет его (`PATCH` с `version`) и подаёт — `DRAFT → SUBMITTED`.
2. Переход пишет событие в outbox; воркер забирает его и вызывает `run_pipeline()`.
3. Конвейер: `VALIDATING → ENRICHING` (8 источников параллельно) `→ SCORING → DECISION` → исход.
4. Исходы: `APPROVED`, `COUNTER_OFFER` (до 3 вариантов), `INFO_REQUESTED`, `MANUAL_REVIEW`, `REJECTED`.
5. Клиент принимает оферту → договор → код подписания на экране → `SIGNED → DISBURSING → DISBURSED`.

После решения конвейер, уже без блокировки заявки, просит у LLM объяснение (профиль `ai`, `explain_decision()` в `run.py`); без LLM `decision.explanation = null`.

Таймеры (`applications.next_action_at`): истечение черновика (30 дней), дозапроса (3 дня), оферты (5 дней),
подписания (3 дня); повтор обогащения каждые 30 с (до 30 минут, потом ручная проверка) и выдачи.

## Запуск без Docker

```bash
docker compose up -d postgres mocks
cd backend && uv sync
export DATABASE_URL=postgresql+psycopg://credit:credit@localhost:5433/credit MOCKS_URL=http://localhost:8090 PYTHONPATH=..
uv run alembic upgrade head && uv run python -m app.seed
uv run uvicorn app.main:app --reload      # API на :8000, Swagger — /docs
uv run python -m app.worker               # в другом терминале
```

`PYTHONPATH=..` нужен, чтобы импортировались `risk/` и `shared/` из корня репозитория (в Docker это уже настроено).

## Тесты

```bash
cd backend && uv run pytest -q
```

- По умолчанию база — SQLite-файл, схема из миграций (не `create_all`).
- `TEST_DATABASE_URL=postgresql+psycopg://user:pass@host:port/db` — те же тесты на Postgres; схема `public`
  пересоздаётся на каждый тест, поэтому база должна быть отдельной.
- `tests/test_api.py` — сквозные сценарии TS-01…TS-07 через HTTP; каждый ответ сверяется со схемой
  `openapi.yaml`, отдельный тест проверяет, что все эндпоинты описаны в спеке и наоборот.
- `tests/test_risk_stub.py` — golden-тесты: все пять персон получают ожидаемые балл и исход.
- Тесты-сторожа документации: `docs/state-machine.md` и `docs/data-model.md` должны совпадать с кодом.

## Как поменять

| Что | Где | Что ещё сделать |
|---|---|---|
| Статусы и переходы | `TRANSITIONS` в `app/state_machine.py` | `uv run python -m app.state_machine`; новый статус — ещё enum, миграция и `copy/ru.json` |
| Таблицы | `app/models.py` | `uv run alembic revision --autogenerate -m "…"`, проверить файл, `uv run python -m app.data_model` |
| Пороги и ставки | `PUT /admin/policy` (без релиза); значения по умолчанию — `POLICY_V1` в `risk/policy.py` | новый параметр — ещё поле в `PolicyParams` (`app/policy.py`) и схема в `openapi.yaml` |
| Продукты | `risk/products.py` | `make seed` |
| Эндпоинт | `app/api/*` и `backend/openapi.yaml` | тест паритета роутов упадёт, если забыть спеку |

## Стыки с другими ролями

- **Risk & AI.** Вся логика — в `risk/`: признаки (`features.py`), scorecard, политика, `score()` и
  `decide()` (`api.py`), продукты, калькулятор. Бэкенд вызывает их через адаптер
  `app/pipeline/risk.py`; новая версия модели или политики подключается без правок конвейера.
  Параметры политики админка версионирует по схеме `POLICY_V1`.
- **Platform.** Внешние источники — `HttpSources` в `app/pipeline/sources.py`: ретраи, circuit breaker
  и кэш по ИНН (`app/pipeline/resilience.py`); состояние breaker'а пишется в `external_checks.circuit_breaker`.
  Проверка токена — `current_user()` в `app/security.py` (сюда — OIDC, если вернёмся к Keycloak).
- **Капитан.** Валидаторы ИНН/ОГРН — `shared/validators.py`; тексты кодов ошибок и статусов — `copy/ru.json`.
