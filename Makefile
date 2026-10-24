.DEFAULT_GOAL := help
COMPOSE := docker compose
MOCKS_URL ?= http://localhost:8090

.PHONY: help env up down logs ps seed test lint lock demo-reset chaos chaos-bki-down chaos-egrul-slow chaos-off

help: ## Список команд
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

env: ## Создать .env из .env.example, если его нет
	@test -f .env || cp .env.example .env

up: env ## Собрать и поднять все сервисы
	$(COMPOSE) up -d --build --wait

down: ## Остановить сервисы
	$(COMPOSE) down

logs: ## Логи всех сервисов
	$(COMPOSE) logs -f --tail=100

ps: ## Состояние сервисов
	$(COMPOSE) ps

seed: env ## Перезалить демо-данные (идемпотентно, дублей не будет)
	$(COMPOSE) run --rm --build migrate python -m app.seed

test: ## Тесты backend и mocks
	cd backend && uv run pytest
	cd mocks && uv run pytest

lint: ## Линтеры
	uvx ruff@0.13.3 check .
	uvx ruff@0.13.3 format --check .

lock: ## Обновить lock-файлы после правки зависимостей
	cd backend && uv lock
	cd mocks && uv lock

demo-reset: env ## Снести данные и поднять чистое окружение
	$(COMPOSE) down -v
	$(COMPOSE) up -d --build --wait


chaos: ## Хаос-режим: текущие сбои источников
	@curl -fsS $(MOCKS_URL)/admin/chaos; echo

chaos-bki-down: ## Хаос-режим: уронить БКИ (TS-06)
	@curl -fsS -X POST $(MOCKS_URL)/admin/chaos -H 'Content-Type: application/json' -d '{"source":"BKI"}' >/dev/null && echo "БКИ отвечает 503"

chaos-egrul-slow: ## Хаос-режим: ЕГРЮЛ отвечает 8 с — дольше таймаута источника
	@curl -fsS -X POST $(MOCKS_URL)/admin/chaos -H 'Content-Type: application/json' -d '{"source":"EGRUL","error_rate":0,"latency_ms":8000}' >/dev/null && echo "ЕГРЮЛ отвечает за 8 с"

chaos-off: ## Хаос-режим: все источники снова здоровы
	@curl -fsS -X DELETE $(MOCKS_URL)/admin/chaos >/dev/null && echo "Все источники в норме"
