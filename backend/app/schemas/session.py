"""Pydantic-схемы для учебных сессий (Sessions API)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

SessionStatus = Literal[
    "proposed",
    "agreed",
    "in_progress",
    "completed",
    "under_review",
    "cancelled",
    "rejected",
]

SessionRoleFilter = Literal["mentor", "learner"]


class SessionCreate(BaseModel):
    """Запрос на создание предложения учебного занятия."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    mentorId: UUID
    skillId: UUID
    topic: str = Field(min_length=1, max_length=255)
    message: str | None = Field(default=None, min_length=1, max_length=10000)

    @field_validator("message", mode="before")
    @classmethod
    def _empty_message_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class SessionCompleteRequest(BaseModel):
    """Опциональное тело запроса при завершении занятия (уточнение навыка ментором)."""

    model_config = ConfigDict(extra="forbid")

    skillId: UUID | None = None


class SessionDisputeRequest(BaseModel):
    """Запрос на оспаривание завершения занятия."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)


class SessionParticipantResponse(BaseModel):
    """Публичная информация об участнике сессии."""

    id: UUID
    displayName: str
    avatarUrl: str | None = None


class SessionSkillResponse(BaseModel):
    """Краткая информация о навыке сессии."""

    id: UUID
    name: str


class SessionResponse(BaseModel):
    """Детальная информация об учебной сессии."""

    id: UUID
    mentor: SessionParticipantResponse
    student: SessionParticipantResponse
    skill: SessionSkillResponse
    conversationId: UUID | None = None
    topic: str
    status: SessionStatus
    startTime: datetime | None = None
    endTime: datetime | None = None
    disputeDeadline: datetime | None = None
    disputeReason: str | None = None
    disputedAt: datetime | None = None
    hasReview: bool = False
    createdAt: datetime


class SessionPageResponse(BaseModel):
    """Информация о курсорной пагинации списка сессий."""

    limit: int
    nextCursor: str | None = None


class SessionListResponse(BaseModel):
    """Список учебных сессий пользователя."""

    items: list[SessionResponse]
    page: SessionPageResponse
    total: int
    limit: int
    offset: int
