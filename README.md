# MentorProof

Платформа взаимного обучения и подтверждения профессиональных навыков
(Proof-of-Skill).

**Стек:** FastAPI · React (Vite) · PostgreSQL · Docker Compose.

## Быстрый старт

Требования: Docker Engine 24+, Docker Compose v2.24+.

```bash
cp .env.example .env     # Linux / macOS
copy .env.example .env   # Windows
docker compose up -d --build --wait
```

В `.env` задан `COMPOSE_FILE=infra/docker-compose.dev.yml`, поэтому флаги
`-f` и `--env-file` не нужны. Команда работает одинаково на Linux, macOS и
Windows.

На Linux/macOS можно короче:

```bash
make up
```

`make up` сам создаст `.env` из `.env.example`, если файла ещё нет.
Остальные команды: `make help`, `make down`, `make logs`, `make ps`,
`make clean`.

После запуска доступны:

| Сервис     | Адрес                            |
| ---------- | -------------------------------- |
| Frontend   | http://localhost:5173            |
| Backend    | http://localhost:8000            |
| Swagger    | http://localhost:8000/docs       |
| Health     | http://localhost:8000/health     |
| PostgreSQL | `localhost:5432` (`mentorproof`) |

Остановка:

```bash
docker compose down      # любая ОС
make down                # Linux / macOS
```

Остановка с удалением данных PostgreSQL и `node_modules`:

```bash
docker compose down -v   # любая ОС
make clean               # Linux / macOS
```

Подробнее — в [`infra/README.md`](infra/README.md).

## Проверки до push

После `docker compose up -d --build --wait` все проверки можно запускать внутри
контейнеров — локальная установка Python или Node.js не требуется.

| Задача                | Linux / macOS | Windows и любая ОС с Docker Compose |
| --------------------- | ------------- | ----------------------------------- |
| Все проверки как в CI | `make check`  | `docker compose exec -T backend python -m ruff check .`<br>`docker compose exec -T backend python -m ruff format --check .`<br>`docker compose exec -T backend python -m mypy app scripts`<br>`docker compose exec -T -e TEST_DATABASE_URL=postgresql+asyncpg://mentorproof:mentorproof@db:5432/mentorproof_test backend python -m pytest -v`<br>`docker compose exec -T frontend npm run lint`<br>`docker compose exec -T frontend npm test`<br>`docker compose exec -T frontend npm run build` |
| Автоисправление       | `make fix`    | `docker compose exec -T backend python -m ruff check --fix .`<br>`docker compose exec -T backend python -m ruff format .`<br>`docker compose exec -T frontend npm run lint -- --fix` |
| Все тесты             | `make test`   | `docker compose exec -T -e TEST_DATABASE_URL=postgresql+asyncpg://mentorproof:mentorproof@db:5432/mentorproof_test backend python -m pytest -v`<br>`docker compose exec -T frontend npm test` |

Для проверок перед каждым коммитом установите `pre-commit` один раз на машине,
где выполняете коммиты:

```bash
pip install pre-commit
pre-commit install
```

Хуки используют уже запущенные Docker-контейнеры и останавливают коммит при
ошибках Ruff или ESLint. Для автоисправления перед повторным добавлением файлов
в индекс используйте `make fix`. Для форматирования при сохранении добавлены
рекомендуемые настройки и расширения VS Code в `.vscode/`.

## Структура проекта

```text
backend/   FastAPI-приложение, Alembic, тесты
frontend/  React-приложение на Vite
infra/     Docker Compose и инфраструктурные конфиги
docs/      ТЗ, API-контракт, схема БД, git-workflow
.github/   CI
```

## Документация

- [Техническое задание](docs/ТЗ_2.0.md)
- [API-контракт](docs/API-контракт.md)
- [Схема БД](docs/Схема_БД.md)
- [Git workflow](docs/git-workflow.md)
