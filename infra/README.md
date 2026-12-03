# Инфраструктура

Локальный dev-стенд на Docker Compose: backend, frontend и PostgreSQL.

## Быстрый старт

Из корня репозитория:

```bash
make up
```

Команда создаст `.env` из `.env.example` (если его нет), соберёт образы и
дождётся healthy-статуса всех сервисов.

<details>
<summary>Без make</summary>

```bash
cp .env.example .env
docker compose up -d --build --wait
```

В `.env` задан `COMPOSE_FILE=infra/docker-compose.dev.yml`, поэтому compose
сам находит файл конфигурации и подставляет значения из `.env`. Флаги `-f`
и `--env-file` не нужны.

</details>

## Сервисы

| Сервис   | Контейнер              | Адрес                        |
| -------- | ---------------------- | ---------------------------- |
| frontend | `mentorproof-frontend` | http://localhost:5173        |
| backend  | `mentorproof-backend`  | http://localhost:8000        |
| db       | `mentorproof-db`       | `localhost:5432`             |

- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Полезные команды

```bash
make ps             # статус и healthcheck
make logs           # логи всех сервисов
make logs-backend   # логи одного сервиса
make build          # пересобрать образы
make deps           # обновить node_modules после изменения package-lock.json
make restart        # перезапустить стенд
make down           # остановить стенд
make clean          # остановить и удалить volumes
```

Полный список: `make help`.

## Особенности

- **Hot reload backend:** каталог `backend/app` смонтирован в контейнер,
  uvicorn запущен с `--reload`.
- **Hot reload frontend:** каталог `frontend` смонтирован в контейнер,
  Vite dev server слушает `0.0.0.0:5173`.
- **node_modules** хранятся в named volume `frontend_node_modules`, чтобы не
  засорять рабочую копию. После изменения `package-lock.json` выполните
  `make deps`.
- **Данные PostgreSQL** хранятся в named volume `pg_data`.
- **Порты** можно изменить в `.env` (`BACKEND_PORT`, `FRONTEND_PORT`,
  `POSTGRES_HOST_PORT`).
