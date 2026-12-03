"""Бизнес-логика каталога категорий и навыков."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.repositories.catalog_repository import catalog_repository


async def get_categories(db: AsyncSession) -> list[dict]:
    """Получить список категорий."""

    categories = await catalog_repository.list_categories(session=db)

    return [
        {
            "id": category.id,
            "name": category.name,
            "description": category.description,
            "parentId": category.parent_id,
        }
        for category in categories
    ]


async def get_category_by_id(category_id: UUID, db: AsyncSession) -> dict:
    """Получить категорию по идентификатору."""

    category = await catalog_repository.get_category_by_id(category_id, session=db)

    if category is None:
        raise AppError(
            status_code=404,
            code="CATEGORY_NOT_FOUND",
            message="Категория не найдена",
        )

    return {
        "id": category.id,
        "name": category.name,
        "description": category.description,
        "parentId": category.parent_id,
    }


async def get_skills(
    db: AsyncSession,
    category_id: UUID | None = None,
    query: str | None = None,
    limit: int = 20,
    cursor: UUID | None = None,
) -> dict:
    """Получить список навыков с фильтрацией и пагинацией."""

    if query is not None:
        query = query.strip()

        if not query:
            query = None

    try:
        rows, next_cursor = await catalog_repository.list_skills(
            session=db,
            category_id=category_id,
            query=query,
            limit=limit,
            cursor=cursor,
        )
    except ValueError as exc:
        raise AppError(
            status_code=400,
            code="INVALID_CURSOR",
            message="Передан некорректный курсор",
        ) from exc

    items = [
        {
            "id": skill.id,
            "name": skill.name,
            "description": skill.description,
            "category": {
                "id": category.id,
                "name": category.name,
            },
            "status": skill.status,
        }
        for skill, category in rows
    ]

    return {
        "items": items,
        "page": {
            "limit": limit,
            "nextCursor": next_cursor,
        },
    }


async def get_skill_by_id(skill_id: UUID, db: AsyncSession) -> dict:
    """Получить навык по идентификатору."""

    skill = await catalog_repository.get_skill_by_id(skill_id, session=db)

    if skill is None or skill.status != "active":
        raise AppError(
            status_code=404,
            code="SKILL_NOT_FOUND",
            message="Навык не найден",
        )

    category = await catalog_repository.get_category_by_id(skill.category_id, session=db)

    if category is None:
        raise AppError(
            status_code=404,
            code="CATEGORY_NOT_FOUND",
            message="Категория навыка не найдена",
        )

    return {
        "id": skill.id,
        "name": skill.name,
        "description": skill.description,
        "category": {
            "id": category.id,
            "name": category.name,
        },
        "status": skill.status,
    }
