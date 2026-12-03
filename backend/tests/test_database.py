import os
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Обеспечиваем наличие тестового URL до импорта database.py, если локально нет .env
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://test_user:test_pass@localhost:5432/test_db",
)

from app.core import database
from app.core.config import Settings
from app.core.database import AsyncSessionLocal, engine, get_db


def test_settings_builds_async_url_from_components():
    """Проверка сборки ASYNC_DATABASE_URL из отдельных параметров."""
    cfg = Settings(
        DATABASE_URL=None,
        POSTGRES_USER="user1",
        POSTGRES_PASSWORD="secret",
        POSTGRES_HOST="db",
        POSTGRES_PORT=5432,
        POSTGRES_DB="test_db",
    )
    assert cfg.ASYNC_DATABASE_URL == "postgresql+asyncpg://user1:secret@db:5432/test_db"


def test_settings_converts_sync_url_to_asyncpg():
    """Проверка конвертации синхронного DATABASE_URL в postgresql+asyncpg."""
    cfg = Settings(DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/mydb")
    assert cfg.ASYNC_DATABASE_URL == "postgresql+asyncpg://u:p@localhost:5432/mydb"


def test_settings_accepts_openpage_database_environment(monkeypatch):
    for name in ("USER", "PASSWORD", "HOST", "PORT", "DB"):
        monkeypatch.delenv(f"POSTGRES_{name}", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_HOST", "postgresql")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "app")
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "test@p:a/ss")

    cfg = Settings(_env_file=None)

    assert (
        cfg.ASYNC_DATABASE_URL == "postgresql+asyncpg://app:test%40p%3Aa%2Fss@postgresql:5432/app"
    )


def test_settings_raises_when_credentials_missing():
    """Проверка ошибки валидации, если не заданы ни DATABASE_URL, ни POSTGRES_*."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL=None,
            POSTGRES_USER=None,
            POSTGRES_PASSWORD=None,
            POSTGRES_DB=None,
        )


@pytest.mark.asyncio
async def test_get_db_yields_and_closes_session(monkeypatch):
    """Проверка выдачи и закрытия асинхронной сессии после использования."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_session
    mock_cm.__aexit__.return_value = False

    mock_session_factory = MagicMock(return_value=mock_cm)
    monkeypatch.setattr(database, "AsyncSessionLocal", mock_session_factory)

    db_generator = get_db()
    session = await anext(db_generator)

    assert session is mock_session

    await db_generator.aclose()
    mock_cm.__aexit__.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_db_rollbacks_on_exception(monkeypatch):
    """Проверка отката транзакции (rollback) при возникновении ошибки в эндпоинте."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_session
    mock_cm.__aexit__.return_value = False

    mock_session_factory = MagicMock(return_value=mock_cm)
    monkeypatch.setattr(database, "AsyncSessionLocal", mock_session_factory)

    db_generator = get_db()
    await anext(db_generator)

    with pytest.raises(RuntimeError, match="boom"):
        await db_generator.athrow(RuntimeError("boom"))

    mock_session.rollback.assert_awaited_once()
    mock_cm.__aexit__.assert_awaited_once()


@pytest.mark.asyncio
async def test_database_connection():
    """Интеграционная проверка подключения к PostgreSQL (пропускается, если БД недоступна)."""
    try:
        async with engine.connect() as connection:
            result = (await connection.execute(text("SELECT current_database()"))).scalar()
    except Exception:
        pytest.skip("PostgreSQL сервер не запущен или не настроен локально")
    finally:
        await engine.dispose()

    assert isinstance(result, str) and len(result) > 0


@pytest.mark.asyncio
async def test_database_session():
    """Интеграционная проверка выполнения запроса через AsyncSessionLocal."""
    try:
        async with AsyncSessionLocal() as session:
            result = (await session.execute(text("SELECT 1"))).scalar()
    except Exception:
        pytest.skip("PostgreSQL сервер не запущен или не настроен локально")
    finally:
        await engine.dispose()

    assert result == 1
