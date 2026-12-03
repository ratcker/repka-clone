"""Pydantic-схемы для каталога категорий и навыков."""

from uuid import UUID

from pydantic import BaseModel


class CategoryResponse(BaseModel):
    """Схема ответа с информацией о категории."""

    id: UUID
    name: str
    description: str | None
    parentId: UUID | None = None


class SkillCategoryResponse(BaseModel):
    """Краткая информация о категории, к которой относится навык."""

    id: UUID
    name: str


class SkillResponse(BaseModel):
    """Схема ответа с информацией об одном навыке."""

    id: UUID
    name: str
    description: str | None
    category: SkillCategoryResponse
    status: str


class SkillPageResponse(BaseModel):
    """Информация о пагинации списка навыков."""

    limit: int
    nextCursor: str | None


class SkillListResponse(BaseModel):
    """Схема ответа со списком навыков."""

    items: list[SkillResponse]
    page: SkillPageResponse
