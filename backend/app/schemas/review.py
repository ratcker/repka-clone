"""Схемы отзывов об учебных сессиях."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreateRequest(BaseModel):
    """Данные для создания отзыва."""

    model_config = ConfigDict(str_strip_whitespace=True)

    knowledgeScore: int = Field(ge=1, le=5)
    communicationScore: int = Field(ge=1, le=5)
    effectivenessScore: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewScoresResponse(BaseModel):
    """Оценки по трём критериям."""

    knowledge: int
    communication: int
    effectiveness: int


class ReviewAuthorResponse(BaseModel):
    """Публичная информация об авторе отзыва."""

    id: UUID
    displayName: str
    avatarUrl: str | None = None


class ReviewSkillResponse(BaseModel):
    """Краткая информация о навыке отзыва."""

    id: UUID
    name: str


class ReviewResponse(BaseModel):
    """Полная информация об отзыве."""

    id: UUID
    sessionId: UUID
    authorId: UUID
    recipientId: UUID
    skillId: UUID
    author: ReviewAuthorResponse | None = None
    skill: ReviewSkillResponse | None = None
    scores: ReviewScoresResponse
    comment: str | None
    createdAt: datetime


class ReviewListResponse(BaseModel):
    """Список отзывов пользователя."""

    items: list[ReviewResponse]
