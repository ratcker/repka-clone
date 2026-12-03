# MentorProof — команды для локальной разработки.
# Запуск: make help

COMPOSE ?= docker compose
COMPOSE_FILE ?= infra/docker-compose.dev.yml
ENV_FILE ?= .env
COMPOSE_CMD = $(COMPOSE)

-include $(ENV_FILE)

POSTGRES_USER ?= mentorproof
POSTGRES_PASSWORD ?= mentorproof
POSTGRES_DB ?= mentorproof
TEST_DATABASE_URL ?= postgresql+asyncpg://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@db:5432/$(POSTGRES_DB)_test

.DEFAULT_GOAL := help

.PHONY: help env config up down restart ps logs logs-backend logs-frontend logs-db build deps shell-backend shell-db check fix test backend-check frontend-check backend-test frontend-test clean

help: ## Показать список команд
	@echo "MentorProof — локальная разработка"
	@echo ""
	@echo "  make up              собрать и запустить стенд"
	@echo "  make down            остановить стенд (данные сохраняются)"
	@echo "  make restart         перезапустить стенд"
	@echo "  make check           запустить все проверки как в CI"
	@echo "  make fix             автоматически исправить форматирование и lint"
	@echo "  make test            запустить все тесты в контейнерах"
	@echo "  make ps              статус контейнеров и healthcheck"
	@echo "  make logs            логи всех сервисов"
	@echo "  make logs-backend    логи backend"
	@echo "  make logs-frontend   логи frontend"
	@echo "  make logs-db         логи PostgreSQL"
	@echo "  make build           пересобрать образы"
	@echo "  make deps            обновить node_modules после изменения package-lock.json"
	@echo "  make config          проверить compose-конфиг"
	@echo "  make shell-backend   shell внутри backend"
	@echo "  make shell-db        shell внутри PostgreSQL"
	@echo "  make clean           остановить и удалить контейнеры и volumes"

env: ## Создать .env из .env.example и задать COMPOSE_FILE
	@test -f $(ENV_FILE) || (cp .env.example $(ENV_FILE) && echo "Создан $(ENV_FILE) из .env.example")
	@grep -q '^COMPOSE_FILE=' $(ENV_FILE) || echo 'COMPOSE_FILE=$(COMPOSE_FILE)' >> $(ENV_FILE)

config: env ## Проверить compose-конфиг
	$(COMPOSE_CMD) config

up: env ## Собрать и запустить стенд
	$(COMPOSE_CMD) up -d --build --wait

down: env ## Остановить стенд
	$(COMPOSE_CMD) down

restart: down up ## Перезапустить стенд

ps: env ## Статус контейнеров
	$(COMPOSE_CMD) ps

logs: env ## Логи всех сервисов
	$(COMPOSE_CMD) logs -f

logs-backend: env ## Логи backend
	$(COMPOSE_CMD) logs -f backend

logs-frontend: env ## Логи frontend
	$(COMPOSE_CMD) logs -f frontend

logs-db: env ## Логи PostgreSQL
	$(COMPOSE_CMD) logs -f db

build: env ## Пересобрать образы
	$(COMPOSE_CMD) build

deps: env ## Обновить node_modules после изменения package-lock.json
	$(COMPOSE_CMD) run --rm --no-deps frontend npm ci --no-audit --no-fund

check: backend-check frontend-check ## Запустить lint, typecheck, tests и build как в CI

backend-check: env ## Проверки backend внутри контейнера
	$(COMPOSE_CMD) exec -T backend ruff check .
	$(COMPOSE_CMD) exec -T backend ruff format --check .
	$(COMPOSE_CMD) exec -T backend mypy app scripts
	$(COMPOSE_CMD) exec -T -e TEST_DATABASE_URL=$(TEST_DATABASE_URL) backend pytest -v

frontend-check: env ## Проверки frontend внутри контейнера
	$(COMPOSE_CMD) exec -T frontend npm run lint
	$(COMPOSE_CMD) exec -T frontend npm test
	$(COMPOSE_CMD) exec -T frontend npm run build

fix: env ## Автоматически исправить форматирование и lint
	$(COMPOSE_CMD) exec -T backend ruff check --fix .
	$(COMPOSE_CMD) exec -T backend ruff format .
	$(COMPOSE_CMD) exec -T frontend npm run lint -- --fix

test: backend-test frontend-test ## Запустить все тесты внутри контейнеров

backend-test: env ## Тесты backend
	$(COMPOSE_CMD) exec -T -e TEST_DATABASE_URL=$(TEST_DATABASE_URL) backend pytest -v

frontend-test: env ## Тесты frontend
	$(COMPOSE_CMD) exec -T frontend npm test

shell-backend: env ## Shell внутри backend
	$(COMPOSE_CMD) exec backend sh

shell-db: env ## Shell внутри PostgreSQL
	$(COMPOSE_CMD) exec db sh

clean: env ## Остановить стенд и удалить volumes
	$(COMPOSE_CMD) down -v --remove-orphans
