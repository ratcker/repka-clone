"""Pydantic-схемы для показателей репутации (Hard/Soft Skills, Karma)."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel

MetricStatus = Literal["available", "insufficient_data"]


class SoftSkillsResponse(BaseModel):
    """Общий показатель коммуникативных навыков пользователя."""

    value: float | None = None
    status: MetricStatus
    description: str


class HardSkillMetricResponse(BaseModel):
    """Статистика и оценка Hard Skills пользователя по конкретному навыку."""

    skillId: UUID
    skillName: str
    completedSessionsCount: int
    uniqueLearnersCount: int
    reviewsCount: int
    averageScore: float | None = None
    status: MetricStatus


class UserMetricsResponse(BaseModel):
    """Сводка всех репутационных показателей пользователя."""

    userId: UUID
    completedSessionsCount: int
    uniqueLearnersCount: int = 0
    reviewsCount: int
    softSkills: SoftSkillsResponse
    karma: int
    hardSkills: list[HardSkillMetricResponse]


class UserSkillsResponse(BaseModel):
    """Список навыков пользователя с их статистикой."""

    userId: UUID
    items: list[HardSkillMetricResponse]
