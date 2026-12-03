"""PostgreSQL catalog repository implementation for categories and skills."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.skill_tag import SkillTag


@dataclass
class CategoryRecord:
    """Запись тематической категории."""

    id: UUID
    name: str
    description: str | None = None
    parent_id: UUID | None = None


@dataclass
class SkillRecord:
    """Запись навыка."""

    id: UUID
    category_id: UUID
    name: str
    description: str | None = None
    status: str = "active"


class PostgresCatalogRepository:
    """Репозиторий категорий и навыков на базе PostgreSQL и SQLAlchemy."""

    @staticmethod
    def _category_to_record(category: Category) -> CategoryRecord:
        return CategoryRecord(
            id=category.id,
            name=category.name,
            description=category.description,
            parent_id=category.parent_id,
        )

    @staticmethod
    def _skill_to_record(skill: SkillTag) -> SkillRecord:
        return SkillRecord(
            id=skill.id,
            category_id=skill.category_id,
            name=skill.name,
            description=skill.description,
            status=skill.status,
        )

    async def list_categories(self, session: AsyncSession) -> list[CategoryRecord]:
        """Вернуть список всех категорий."""
        stmt = select(Category).order_by(Category.name)
        result = await session.execute(stmt)
        categories = result.scalars().all()
        return [self._category_to_record(c) for c in categories]

    async def get_category_by_id(
        self,
        category_id: UUID,
        session: AsyncSession,
    ) -> CategoryRecord | None:
        """Найти категорию по идентификатору."""
        stmt = select(Category).where(Category.id == category_id)
        result = await session.execute(stmt)
        category = result.scalar_one_or_none()
        if category is None:
            return None
        return self._category_to_record(category)

    async def list_skills(
        self,
        session: AsyncSession,
        category_id: UUID | None = None,
        query: str | None = None,
        limit: int = 20,
        cursor: UUID | None = None,
    ) -> tuple[list[tuple[SkillRecord, CategoryRecord]], str | None]:
        """Вернуть отфильтрованный список активных навыков с категориями и пагинацией.

        Raises:
            ValueError: Если ``limit < 1`` или передан некорректный ``cursor``.
        """
        if limit < 1:
            raise ValueError("limit должен быть больше 0")

        stmt = (
            select(SkillTag, Category)
            .join(Category, SkillTag.category_id == Category.id)
            .where(SkillTag.status == "active")
        )

        if category_id is not None:
            stmt = stmt.where(SkillTag.category_id == category_id)

        if query:
            search_query = query.strip()
            if search_query:
                escaped_query = (
                    search_query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                )
                stmt = stmt.where(SkillTag.name.ilike(f"%{escaped_query}%", escape="\\"))

        if cursor is not None:
            cursor_check = await session.execute(
                select(SkillTag.id).where(
                    SkillTag.id == cursor,
                    SkillTag.status == "active",
                )
            )
            if cursor_check.scalar_one_or_none() is None:
                raise ValueError("Некорректный cursor")

            stmt = stmt.where(SkillTag.id > cursor)

        stmt = stmt.order_by(SkillTag.id).limit(limit + 1)
        rows = (await session.execute(stmt)).all()

        has_more = len(rows) > limit
        page_rows = rows[:limit]

        next_cursor = str(page_rows[-1][0].id) if has_more and page_rows else None
        records = [
            (self._skill_to_record(skill), self._category_to_record(category))
            for skill, category in page_rows
        ]

        return records, next_cursor

    async def get_skill_by_id(
        self,
        skill_id: UUID,
        session: AsyncSession,
    ) -> SkillRecord | None:
        """Найти навык по идентификатору."""
        stmt = select(SkillTag).where(SkillTag.id == skill_id)
        result = await session.execute(stmt)
        skill = result.scalar_one_or_none()
        if skill is None:
            return None
        return self._skill_to_record(skill)


catalog_repository = PostgresCatalogRepository()
