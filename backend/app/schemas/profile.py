"""Pydantic-схемы для профиля пользователя."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileUpdateRequest(BaseModel):
    """Поля, которые пользователь может изменить."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    displayName: str | None = Field(default=None, min_length=1, max_length=50)
    avatarUrl: str | None = Field(default=None, max_length=2048)
    bio: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=100)

    @field_validator("avatarUrl")
    @classmethod
    def validate_avatar_url(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if not (
            value.startswith("http://")
            or value.startswith("https://")
            or value.startswith("/avatars/")
        ):
            raise ValueError("Ссылка на аватар должна начинаться с http:// или https://")
        return value


class ProfileResponse(BaseModel):
    """Данные профиля, возвращаемые API."""

    userId: UUID
    displayName: str
    avatarUrl: str | None
    bio: str | None
    location: str | None
    updatedAt: datetime


class PublicProfileResponse(BaseModel):
    """Публичная карточка пользователя."""

    userId: UUID
    displayName: str
    avatarUrl: str | None
    bio: str | None
    location: str | None
