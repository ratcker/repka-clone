from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_PROJECT_ROOT = _BACKEND_DIR.parent
_DEFAULT_DEV_SECRET_KEY = "mentorproof-dev-secret-key-change-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_PROJECT_ROOT / ".env", _BACKEND_DIR / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: Literal["dev", "test", "prod"] = "dev"
    DEBUG: bool = False

    SECRET_KEY: str = Field(
        default=_DEFAULT_DEV_SECRET_KEY,
        validation_alias=AliasChoices("SECRET_KEY", "JWT_SECRET_KEY"),
        min_length=32,
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1)
    ALLOWED_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    )

    POSTGRES_USER: str | None = Field(
        default=None, validation_alias=AliasChoices("POSTGRES_USER", "DB_USER")
    )
    POSTGRES_PASSWORD: str | None = Field(
        default=None, validation_alias=AliasChoices("POSTGRES_PASSWORD", "DB_PASSWORD")
    )
    POSTGRES_HOST: str = Field(
        default="localhost", validation_alias=AliasChoices("POSTGRES_HOST", "DB_HOST")
    )
    POSTGRES_PORT: int = Field(
        default=5432, ge=1, le=65535, validation_alias=AliasChoices("POSTGRES_PORT", "DB_PORT")
    )
    POSTGRES_DB: str | None = Field(
        default=None, validation_alias=AliasChoices("POSTGRES_DB", "DB_NAME")
    )

    DATABASE_URL: str | None = None

    DB_POOL_SIZE: int = Field(default=10, ge=1)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0)
    DB_POOL_TIMEOUT: int = Field(default=30, ge=1)
    DB_POOL_RECYCLE: int = Field(default=1800, ge=1)
    DB_POOL_PRE_PING: bool = True

    KARMA_POST_CREATED: int = Field(default=5, ge=1)
    KARMA_COMMENT_CREATED: int = Field(default=2, ge=1)
    KARMA_COMMENT_REACTION_RECEIVED: int = Field(default=10, ge=1)
    MIN_REVIEWS_FOR_SCORE: int = Field(default=1, ge=1)
    SESSION_DISPUTE_WINDOW_HOURS: int = Field(default=72, ge=1)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_config(self) -> "Settings":
        if self.APP_ENV not in ("dev", "test") and self.SECRET_KEY == _DEFAULT_DEV_SECRET_KEY:
            raise ValueError(
                "В окружении prod необходимо задать собственный SECRET_KEY длиной >= 32 символов."
            )
        if not self.DATABASE_URL and not all(
            [self.POSTGRES_USER, self.POSTGRES_PASSWORD, self.POSTGRES_DB]
        ):
            raise ValueError(
                "Необходимо задать DATABASE_URL, DB_USER/DB_PASSWORD/DB_NAME "
                "или POSTGRES_USER/POSTGRES_PASSWORD/POSTGRES_DB."
            )
        return self

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        if self.DATABASE_URL:
            url = make_url(self.DATABASE_URL)
            return url.set(drivername="postgresql+asyncpg").render_as_string(hide_password=False)

        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)


settings = Settings()
