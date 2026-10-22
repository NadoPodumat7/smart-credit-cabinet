# smart-credit-cabinet

Умный кредитный кабинет предпринимателя — Альфа-Хакатон 2026.

> Скелет README. Полную версию по чек-листу ТЗ собирает капитан к вс 25.10.

## Быстрый старт

Нужны Docker 24+ с Compose v2.

```bash
cp .env.example .env
docker compose up -d --build --wait
```

| Сервис | Адрес | Что это |
|---|---|---|
| api | http://localhost:8000/docs | Кредитный API, Swagger |
| mocks | http://localhost:8090/docs | Моки внешних источников |
| postgres | localhost:5433 | БД, учётка из `.env` |

Остальные команды — `make help`.

## Структура репозитория

| Каталог | Что внутри | Владелец |
|---|---|---|
| `backend/` | Кредитный API и воркер конвейера (один образ) | Backend Core, Platform (воркер, обогащение) |
| `frontend/` | Кабинет клиента и кабинет сотрудника | Frontend & UX |
| `mocks/` | Моки ЕГРЮЛ/ЕГРИП, «Прозрачного бизнеса», БКИ, ФССП, КАД, ЕФРСБ, стоп-листа, оборотов, АБС | Platform |
| `risk/` | Признаки, скоринг, движок решения | Risk & AI |
| `data/` | `personas.yaml` — демо-компании, единый источник для моков, тестов и демо | Risk & AI + капитан |
| `docs/` | Архитектура, события, исследование, сценарии | все |
| `deploy/` | Стенд: Caddy, конфигурация VM | Platform |

## Разработка без Docker

Нужен [uv](https://docs.astral.sh/uv/) (`brew install uv`); Python 3.12 uv поставит сам.

```bash
docker compose up -d postgres mocks   # инфраструктура в Docker
cd backend && uv sync && uv run uvicorn app.main:app --reload
cd mocks && uv sync && uv run pytest
uvx pre-commit install                # хуки перед коммитом
```

Новая зависимость: `uv add <пакет>` в каталоге сервиса, коммитить вместе с `uv.lock`.

## Правила

- `main` защищена: только через PR, одно ревью, зелёный CI.
- Контракты (`backend/openapi.yaml`, `risk/features.py`, `risk/api.py`, `data/personas.yaml`, `docs/events.md`, `copy/ru.json`) меняются только с ревью потребителя.
- ИНН демо-компаний не копируются в код — только из `data/personas.yaml`.
