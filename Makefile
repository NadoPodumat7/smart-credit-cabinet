.DEFAULT_GOAL := help
COMPOSE := docker compose

.PHONY: help env up down logs ps seed test lint lock demo-reset

help: ## Список команд
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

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
