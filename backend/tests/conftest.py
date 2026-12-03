"""Общие фикстуры pytest: изолированная тестовая БД PostgreSQL и HTTP-клиент."""

import asyncio
import os
from collections.abc import Iterator

import pytest
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

# URL тестовой БД. Если TEST_DATABASE_URL не задан явно, собираем его
# из учетных данных и POSTGRES_HOST_PORT в .env (с откатом на 127.0.0.1:5432).
from app.core.config import settings as _base_settings  # noqa: E402

_default_port = int(os.getenv("POSTGRES_HOST_PORT", "5432"))
_env_file = _base_settings.model_config.get("env_file", ())
if not os.getenv("POSTGRES_HOST_PORT"):
    for _ef in _env_file:
        try:
            with open(_ef, encoding="utf-8") as _f:
                for _line in _f:
                    if _line.strip().startswith("POSTGRES_HOST_PORT="):
                        _default_port = int(_line.split("=", 1)[1].strip())
        except OSError:
            pass

_default_test_url = (
    f"postgresql+asyncpg://{_base_settings.POSTGRES_USER or 'mentorproof'}:"
    f"{_base_settings.POSTGRES_PASSWORD or 'mentorproof'}@127.0.0.1:{_default_port}/"
    f"{_base_settings.POSTGRES_DB or 'mentorproof'}_test"
)

_test_url = make_url(os.getenv("TEST_DATABASE_URL", _default_test_url)).set(
    drivername="postgresql+asyncpg"
)

if not (_test_url.database or "").endswith("_test"):
    raise RuntimeError(
        f"TEST_DATABASE_URL должен указывать на базу с суффиксом '_test', "
        f"получено: {_test_url.database!r}"
    )

TEST_DATABASE_URL = _test_url.render_as_string(hide_password=False)

# Приложение должно подключаться к тестовой БД, а не к БД из .env.
# Обновляем и переменную окружения, и уже созданный синглтон settings
# до импорта app.core.database, чтобы глобальный engine смотрел на тестовую БД.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
_base_settings.DATABASE_URL = TEST_DATABASE_URL

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import AsyncSessionLocal, Base  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Profile, User  # noqa: E402, F401

# NullPool: соединение не переиспользуется между event loop'ами
# (TestClient и asyncio.run создают разные циклы).
test_engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)


async def _ensure_database_exists() -> None:
    """Создаёт тестовую базу, если её ещё нет."""
    admin_engine = create_async_engine(
        _test_url.set(database="postgres"),
        poolclass=NullPool,
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with admin_engine.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": _test_url.database},
            )
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{_test_url.database}"'))
    finally:
        await admin_engine.dispose()


async def _recreate_schema() -> None:
    """Пересоздаёт таблицы по текущим моделям."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


async def _truncate_tables() -> None:
    """Очищает все таблицы перед тестом."""
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    async with test_engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


async def _drop_schema() -> None:
    """Удаляет таблицы и закрывает соединения после всех тестов."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest.fixture(scope="session")
def test_database() -> Iterator[None]:
    """Готовит тестовую БД один раз на сессию pytest."""
    asyncio.run(_ensure_database_exists())
    asyncio.run(_recreate_schema())
    AsyncSessionLocal.configure(bind=test_engine)
    yield
    asyncio.run(_drop_schema())


@pytest.fixture
def client(test_database: None) -> Iterator[TestClient]:
    """HTTP-клиент приложения с чистой БД для каждого теста."""
    asyncio.run(_truncate_tables())
    with TestClient(app) as test_client:
        yield test_client
