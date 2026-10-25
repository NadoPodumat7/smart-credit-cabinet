# Умный кредитный кабинет предпринимателя

Прототип цифрового кредитного конвейера для малого и микробизнеса — Альфа-Будущее Хакатон 2026.

Предприниматель без финансовой экспертизы проходит путь от потребности до денег и всегда понимает, что происходит. Сотрудник банка видит заявку с полным контекстом и автоматической оценкой и принимает решение там, где автоматика не справляется.

## Версия для проверки

Версия на дедлайн — тег [`v1.0`](https://github.com/NadoPodumat7/smart-credit-cabinet/tree/v1.0) в ветке `main`; коммиты после него к проверке не относятся. Склонировать ровно её: `git clone --branch v1.0 https://github.com/NadoPodumat7/smart-credit-cabinet.git`.

## Быстрый старт

Нужны Docker 24+ с Compose v2.

```bash
git clone https://github.com/NadoPodumat7/smart-credit-cabinet.git
cd smart-credit-cabinet
cp .env.example .env
docker compose up -d --build --wait
```

После запуска откройте:

| Что | Адрес |
|---|---|
| Кабинет клиента | http://localhost:3000 |
| Кабинет сотрудника | http://localhost:3000/bank/queue |
| Swagger кредитного API | http://localhost:8000/docs |
| Swagger моков внешних систем | http://localhost:8090/docs |
| PostgreSQL | localhost:5433, учётка из `.env` |
| Grafana, дашборд «Кредитный конвейер» (`make up-obs`) | http://localhost:3001 — без входа на просмотр |
| Prometheus (`make up-obs`) | http://localhost:9090 |
| Ollama, LLM для объяснения решения (`make up-ai`) | внутри сети compose, наружу не публикуется |

Остальные команды — `make help`.

Публичный стенд: **https://109.172.90.226.sslip.io** — кабинеты (демо-учётки те же, что локально), [`/docs`](https://109.172.90.226.sslip.io/docs) — Swagger API. Как устроен и как выкатить — [`deploy/README.md`](deploy/README.md).

## Требования к окружению

- Docker 24+ и Docker Compose v2.20+ (Docker Desktop на macOS и Windows).
- 2 ГБ свободной RAM (в работе сервисы занимают около 300 МБ, запас — на сборку), около 3 ГБ на диске под образы и кэш сборки; первая сборка — несколько минут.
- Свободные порты: 3000 (кабинеты), 8000 (API), 8090 (моки), 5433 (PostgreSQL). Занят порт — поменяйте `*_PORT` в `.env`.
- Node.js и Python для запуска не нужны: всё собирается внутри Docker.

Профиль `ai` (`make up-ai`, объяснение решения через локальную LLM): дополнительно около 6 ГБ RAM и 3 ГБ на диске под модель; первый запуск скачивает модель (около 2,5 ГБ) и занимает несколько минут. Видеокарта не нужна. Без профиля всё работает, объяснение собирается из шаблонов `copy/ru.json`.

## Учётные записи

| Логин | Пароль | Роль | Персона |
|---|---|---|---|
| client.green | `demo` | Клиент | ООО «Северный ветер» — автоодобрение |
| client.yellow | `demo` | Клиент | ИП Котова А. С. — контрпредложение |
| client.info | `demo` | Клиент | ООО «Мебельная мастерская Дубрава» — дозапрос |
| client.manual | `demo` | Клиент | ООО «ТехноПром Логистик» — ручная проверка |
| client.red | `demo` | Клиент | ООО «Стройресурс-Урал» — отказ |
| underwriter | `demo` | Андеррайтер | — |
| admin | `demo` | Администратор политики | — |
| accountant.green, accountant.yellow, … | `demo` | Бухгалтер клиента | Та же организация, что у `client.*`: заполняет заявку и отвечает на дозапросы, но не подаёт и не подписывает |

Пароль у всех демо-учёток один — `DEMO_PASSWORD` из `.env` (по умолчанию `demo`). Все компании и данные вымышленные: [`data/personas.yaml`](data/personas.yaml).

## Сценарий проверки за 15 минут

Полные сценарии с ожидаемым результатом каждого шага — [`docs/test-scenarios.md`](docs/test-scenarios.md). Короткий маршрут:

| Мин | Сценарий | Что сделать | Что увидеть |
|---|---|---|---|
| 0–2 | Запуск | `cp .env.example .env && docker compose up -d --build --wait` | Все сервисы в статусе healthy |
| 2–6 | TS-01 «Зелёная» | Войти `client.green` → мастер → ИНН 7743158819 → анкета → отправить → принять → подписать кодом с экрана | Статусы меняются без перезагрузки; «Одобрено» → «Деньги перечислены» |
| 6–8 | TS-02 «Жёлтая» | Войти `client.yellow` → экспресс-кредит 2,5 млн на 24 мес. | Три варианта вместо отказа и блок «Почему такое решение» |
| 8–12 | TS-04 «Ручная» | `client.manual` подаёт 25 млн под залог → `underwriter` берёт в работу, запрашивает ПТС → клиент отвечает → андеррайтер одобряет | Очередь с SLA, досье с 8 источниками и вкладом факторов, решение MANUAL в истории |
| 12–13 | TS-05 «Красная» | Войти `client.red` → подать 5 млн | Отказ с причинами и советами, скоринг пропущен из-за стоп-фактора |
| 13–15 | TS-06 Хаос | `make chaos-bki-down` → подать заявку `client.green` → `make chaos-off` | «Ждём ответ внешнего источника», затем одобрение без действий клиента (повтор через 30 с) |

Тот же маршрут без интерфейса — коллекция Bruno [`docs/collection/`](docs/collection/): папки 01–06 и негативные проверки 07, запускаются целиком одной кнопкой.

Логи всех сервисов — JSON с `correlation_id`: `make trace CID=<id>` показывает путь одной заявки через api, worker и mocks (id — заголовок `X-Correlation-Id` ответа или поле `correlation_id` в истории заявки). ИНН в логах замаскирован.

Мониторинг: `make up-obs` поднимает всё вместе с Prometheus и Grafana. Дашборд «Кредитный конвейер» на http://localhost:3001 показывает заявки по статусам, решения, обращения к источникам и состояние circuit breaker'а каждого источника, время шагов конвейера и число воркеров. Демо хаоса удобно смотреть на нём: после `make chaos-bki-down` breaker БКИ становится `OPEN`, растёт «Ждут источник», после `make chaos-off` всё возвращается само.

Хаос-режим моков: `make chaos` — текущие сбои, `make chaos-bki-down`, `make chaos-egrul-slow` (ЕГРЮЛ дольше таймаута), `make chaos-off`. Любой источник роняется или замедляется через `POST /admin/chaos` (Swagger моков, раздел «Хаос-режим»), доля ошибок при старте — `MOCK_ERROR_RATE`.

## Архитектура

C4-диаграммы контекста и контейнеров, путь заявки через контейнеры, отказоустойчивость и развёртывание — [`docs/architecture.md`](docs/architecture.md). Коротко: модульный монолит — api и worker из одного образа, конвейер через outbox в PostgreSQL (`SKIP LOCKED`, `--scale worker=2` без изменений кода), внешние источники с ретраями, circuit breaker и кэшем.

Бэкенд: диаграмма состояний заявки и маппинг статусов — [`docs/state-machine.md`](docs/state-machine.md), ER-модель — [`docs/data-model.md`](docs/data-model.md) (обе генерируются из кода, тесты следят за актуальностью), решения и их обоснование — [`docs/backend-decisions.md`](docs/backend-decisions.md), устройство и разработка — [`docs/backend.md`](docs/backend.md).

Риск-модель: решение принимает экспертная scorecard v1 и кредитная политика (`policy/v1.yaml`), рядом как challenger считается логистическая scorecard v2, обученная на синтетике. Факторы, правила, метрики (Gini, KS, PSI, калибровка) и ограничения — [`docs/risk-model.md`](docs/risk-model.md).

События конвейера — [`docs/events.md`](docs/events.md).

## Компоненты

| Сервис | Что делает | Технологии |
|---|---|---|
| frontend | Кабинеты клиента и сотрудника; nginx раздаёт сборку и проксирует `/api` в api (SSE без буферизации) | React, TypeScript, Vite, Ant Design, nginx |
| api | Кредитное API, state machine, RBAC, аудит | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| worker | Обогащение, скоринг, решение, таймеры (outbox) | Тот же образ, что api |
| mocks | Смоделированные ЕГРЮЛ/ЕГРИП, «Прозрачный бизнес», БКИ, ФССП, КАД, ЕФРСБ, стоп-лист, обороты, АБС | FastAPI |
| postgres | Заявки, история, аудит, outbox | PostgreSQL 16 |
| ollama (профиль `ai`) | Объяснение решения простым языком | Модель с открытыми весами |
| prometheus, grafana (профиль `observability`) | Метрики и дашборд | — |

Авторизация — JWT внутри API: `POST /auth/login` → `Authorization: Bearer …`, роли CLIENT, UNDERWRITER, ADMIN и роли внутри организации клиента (руководитель, бухгалтер). Почему не Keycloak — [`docs/backend-decisions.md`](docs/backend-decisions.md), раздел 5.

## Структура репозитория

| Каталог | Что внутри | Владелец |
|---|---|---|
| `backend/` | Кредитный API и воркер конвейера (один образ) | Backend Core, Platform (воркер, обогащение) |
| `frontend/` | Кабинет клиента и кабинет сотрудника | Frontend & UX |
| `mocks/` | Моки ЕГРЮЛ/ЕГРИП, «Прозрачного бизнеса», БКИ, ФССП, КАД, ЕФРСБ, стоп-листа, оборотов, АБС | Platform |
| `risk/` | Признаки, скоринг v1 и v2, движок решения, калькулятор, генератор синтетики, LLM-объяснение | Risk & AI |
| `policy/` | `v1.yaml` — кредитная политика: ставки, лимиты, пороги | Risk & AI |
| `copy/` | `ru.json` — тексты статусов, подсказок и reason codes | Капитан |
| `data/` | `personas.yaml` — демо-компании, единый источник для моков, тестов и демо; `companies.yaml` — ещё 32 синтетические компании для моков | Risk & AI + капитан |
| `docs/` | Архитектура, события, исследование, сценарии | все |
| `deploy/` | Стенд: Caddy, конфигурация VM | Platform |

## Переменные окружения

Все переменные — в [`.env.example`](.env.example); для локального запуска его достаточно скопировать в `.env` без правок. Настройки приложения (`SOURCE_*`, `JWT_*`, сроки), которых нет в `.env`, берут значение по умолчанию из кода; переменные PostgreSQL обязательны.

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | `credit` | База PostgreSQL; на стенде пароль генерируется |
| `POSTGRES_PORT` | `5433` | Порт БД на хосте (5433 — чтобы не конфликтовать с локальным Postgres) |
| `FRONTEND_PORT` | `3000` | Кабинеты клиента и сотрудника |
| `API_PORT` | `8000` | Кредитное API и Swagger |
| `MOCKS_PORT` | `8090` | Моки внешних источников и их Swagger |
| `JWT_SECRET` | демо-строка | Подпись токенов входа; на стенде — случайная, генерируется `deploy.sh` |
| `JWT_TTL_SECONDS` | `28800` | Срок жизни токена, 8 часов |
| `DEMO_PASSWORD` | `demo` | Пароль всех демо-учёток |
| `LOG_LEVEL` | `INFO` | Уровень логов api, worker и mocks |
| `LOG_FORMAT` | `json` | `json` — строка лога = JSON с `correlation_id` (`make trace`), `text` — обычный текст |
| `WORKER_POLL_INTERVAL` | `1.0` | Как часто воркер опрашивает outbox, с |
| `SOURCE_TIMEOUT_SECONDS` | `5` | Таймаут запроса к источнику, с |
| `SOURCE_ATTEMPTS` | `3` | Попыток на запрос (5xx и таймауты повторяются с backoff) |
| `SOURCE_BREAKER_FAILURES` | `3` | Сбоев подряд до открытия circuit breaker'а |
| `SOURCE_BREAKER_COOLDOWN_SECONDS` | `20` | Пауза открытого breaker'а, с; короче `ENRICHMENT_RETRY_SECONDS` |
| `SOURCE_CACHE_TTL_SECONDS` | `300` | Кэш справочных ответов по ИНН (кроме БКИ), с; `0` — выключен |
| `ENRICHMENT_RETRY_SECONDS` | `30` | Повтор обогащения, если источник недоступен, с |
| `MOCK_LATENCY_MS_MIN`, `MOCK_LATENCY_MS_MAX` | `200`, `1500` | Искусственная задержка ответов моков, мс |
| `MOCK_ERROR_RATE` | `0` | Хаос-режим при старте: доля ответов 503 у всех источников |
| `SITE_ADDRESS` | — | Только для стенда: адрес для HTTPS, `deploy.sh` ставит `<IP>.sslip.io` |
| `LLM_URL` | пусто | Адрес Ollama для объяснения решения; `make up-ai` ставит `http://ollama:11434`, пусто — LLM выключена |
| `LLM_MODEL` | `qwen3:4b-instruct-2507-q4_K_M` | Модель для объяснения (открытые веса, Apache-2.0) |
| `LLM_TIMEOUT_SECONDS` | `25` | Сколько ждать ответа LLM, с; не дождались — шаблон из `ru.json` |

Сроки (оферта 5 дней, подписание 3 дня, дозапрос 3 дня, черновик 30 дней, ожидание источника 30 минут) и `SSE_MAX_SECONDS` тоже переопределяются переменными с именами полей из [`backend/app/config.py`](backend/app/config.py) — `OFFER_TTL_DAYS`, `SIGNING_TTL_DAYS` и т. д.; `DATABASE_URL` и `MOCKS_URL` задаёт `docker-compose.yml`.

## API

- OpenAPI: [`backend/openapi.yaml`](backend/openapi.yaml), Swagger UI — http://localhost:8000/docs
- Коллекция запросов Bruno: [`docs/collection/`](docs/collection/) — полный путь пяти персон, роли в организации, политика и негативные проверки (82 запроса с тестами)

## Тесты

`make test` — тесты backend и mocks. Тесты бэкенда по умолчанию идут на SQLite; `TEST_DATABASE_URL=postgresql+psycopg://…` прогоняет их на Postgres (подробнее — [`docs/backend.md`](docs/backend.md)). `make e2e` — сквозные сценарии TS-01…TS-09 через API: вся коллекция Bruno (89 запросов, 163 проверки, около 2 минут) против поднятого стека. Запускается в контейнере Node, ставить ничего не нужно; отчёт — `e2e-report/report.html`.

CI (GitHub Actions, каждый PR и push в main): ruff, тесты backend и mocks, сборка фронта, затем `docker compose up --wait` всех сервисов и `make e2e` на поднятом стеке; отчёт e2e — артефакт сборки.

## Разработка без Docker

Нужен [uv](https://docs.astral.sh/uv/) (`brew install uv`); Python 3.12 uv поставит сам.

```bash
docker compose up -d postgres mocks   # инфраструктура в Docker
cd backend && uv sync                 # дальше команды из backend/
export DATABASE_URL=postgresql+psycopg://credit:credit@localhost:5433/credit MOCKS_URL=http://localhost:8090 PYTHONPATH=..
uv run alembic upgrade head && uv run python -m app.seed
uv run uvicorn app.main:app --reload  # API; в другом терминале: uv run python -m app.worker
cd mocks && uv sync && uv run pytest
uvx pre-commit install                # хуки перед коммитом
```

Новая зависимость: `uv add <пакет>` в каталоге сервиса, коммитить вместе с `uv.lock`.

## Правила

- `main` защищена: только через PR, одно ревью, зелёный CI.
- Контракты (`backend/openapi.yaml`, `risk/features.py`, `risk/api.py`, `data/personas.yaml`, `docs/events.md`, `copy/ru.json`) меняются только с ревью потребителя.
- ИНН демо-компаний не копируются в код — только из `data/personas.yaml`.

## Исследование и продуктовые решения

- [`docs/research.md`](docs/research.md) — рынок, пользователи и JTBD, CustDev, границы процесса, story map, цепочка «боль → фича → экран», MoSCoW и RICE, roadmap.
- [`docs/decisions.md`](docs/decisions.md) — реестр архитектурных и продуктовых решений (ADR) с ссылками на решения модулей.
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — сторонние компоненты, лицензии, данные и смоделированные интеграции.

## Ограничения прототипа

- Внешние системы (ЕГРЮЛ, БКИ, ФССП и др.) смоделированы и отвечают детерминированно по ИНН — см. [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), раздел 8.
- Подписание — кодом в интерфейсе, без SMS и ЭП: ТЗ запрещает внешние каналы в сценарии. Выдача — через мок АБС.
- Данные синтетические; веса балльной карты и PD рейтингов — экспертные допущения. Модель показывает методологию, а не предсказательную силу; в банке её переобучают на реальных данных.
- Вход — JWT внутри API с демо-учётками; корпоративный SSO не подключён.
- KYC/AML и антифрод упрощены до стоп-факторов и флагов на правилах.
- Кредитный комитет и мониторинг после выдачи — за границами MVP, см. roadmap в [`docs/research.md`](docs/research.md).

## Команда

| Роль | Участник |
|---|---|
| Капитан, Product & Delivery | Дилноза Азизова |
| Backend Core | Ксения Понькина |
| Pipeline & Platform | Алёна Сережникова |
| Frontend & UX | Алина Беломестова |
| Risk & AI | Данил Хамитов |
