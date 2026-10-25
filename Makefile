.DEFAULT_GOAL := help
COMPOSE := docker compose
MOCKS_URL ?= http://localhost:8090
# Имя проекта — name: в docker-compose.yml; e2e подключается к его сети
COMPOSE_PROJECT ?= smart-credit-cabinet
BRUNO_CLI := @usebruno/cli@4.2.1
# Модель для профиля ai (make up-ai), веса открытые — THIRD_PARTY_NOTICES.md
LLM_MODEL ?= qwen3:4b-instruct-2507-q4_K_M
NODE_IMAGE := node:22.20.0-alpine3.22

.PHONY: help env up up-obs up-ai down logs trace ps seed demo-fill test e2e deploy stand-reset lint lock demo-reset chaos chaos-bki-down chaos-egrul-slow chaos-off

help: ## Список команд
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

env: ## Создать .env из .env.example, если его нет
	@test -f .env || cp .env.example .env

up: env ## Собрать и поднять все сервисы
	$(COMPOSE) up -d --build --wait

up-obs: env ## Поднять всё вместе с Prometheus и Grafana (http://localhost:3001)
	$(COMPOSE) --profile observability up -d --build --wait

up-ai: env ## Поднять всё вместе с LLM-объяснением решения (Ollama, ещё ~6 ГБ RAM; первый запуск качает модель ~2,5 ГБ)
	LLM_URL=http://ollama:11434 $(COMPOSE) --profile ai up -d --build --wait
	$(COMPOSE) --profile ai exec ollama ollama pull $(LLM_MODEL)

down: ## Остановить сервисы
	$(COMPOSE) down

logs: ## Логи всех сервисов
	$(COMPOSE) logs -f --tail=100

trace: ## Всё по одному correlation-id из логов api, worker и mocks: make trace CID=<id из X-Correlation-Id или истории заявки>
	@test -n "$(CID)" || (echo "Укажите CID=<correlation-id>" && exit 1)
	@$(COMPOSE) logs --no-log-prefix --no-color api worker mocks | grep -F '"correlation_id": "$(CID)"' | sort

ps: ## Состояние сервисов
	$(COMPOSE) ps

seed: env ## Перезалить демо-данные (идемпотентно, дублей не будет)
	$(COMPOSE) run --rm --build migrate python -m app.seed

demo-fill: ## Подать демо-заявки (yellow, info, manual, red; client.green — чистый для TS-01)
	python3 scripts/demo_fill.py http://localhost:8000

test: ## Тесты backend и mocks
	cd backend && uv run pytest
	cd mocks && uv run pytest

e2e: ## e2e: вся коллекция Bruno (TS-01…TS-09) против поднятого стека, Node не нужен; отчёт — e2e-report/
	@mkdir -p e2e-report
	docker run --rm --network $(COMPOSE_PROJECT)_default \
		-v "$(CURDIR)/docs/collection:/collection:ro" -v "$(CURDIR)/e2e-report:/report" -w /collection \
		$(NODE_IMAGE) npx -y $(BRUNO_CLI) run --env local \
		--env-var baseUrl=http://api:8000 --env-var mocksUrl=http://mocks:8090 \
		--reporter-junit /report/junit.xml --reporter-html /report/report.html

deploy: ## Выкатить стенд на ВМ: make deploy HOST=deploy@<IP> (deploy/README.md)
	@test -n "$(HOST)" || (echo "Укажите HOST=логин@IP" && exit 1)
	deploy/deploy.sh $(HOST)

stand-reset: ## Стенд перед репетицией и показом: сбросить данные и подать демо-заявки (HOST=логин@IP)
	@test -n "$(HOST)" || (echo "Укажите HOST=логин@IP" && exit 1)
	deploy/stand-reset.sh $(HOST)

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
