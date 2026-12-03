"""PostgreSQL-репозиторий реакций на комментарии."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reaction import Reaction


class PostgresReactionRepository:
    """Операции с таблицей reactions."""

    async def add_or_get(
        self,
        user_id: UUID,
        comment_id: UUID,
        session: AsyncSession,
    ) -> tuple[Reaction, bool]:
        """Создаёт реакцию или возвращает существующую; флаг указывает, была ли она создана."""
        stmt = (
            pg_insert(Reaction)
            .values(user_id=user_id, comment_id=comment_id)
            .on_conflict_do_nothing(constraint="uq_reactions_user_comment")
            .returning(Reaction)
        )
        reaction = await session.scalar(stmt)
        if reaction is not None:
            return reaction, True

        existing = (
            await session.scalars(
                select(Reaction).where(
                    Reaction.user_id == user_id,
                    Reaction.comment_id == comment_id,
                )
            )
        ).one()
        return existing, False

    async def delete(
        self,
        user_id: UUID,
        comment_id: UUID,
        session: AsyncSession,
    ) -> bool:
        """Удаляет реакцию пользователя с комментария. Возвращает True, если запись была."""
        stmt = (
            delete(Reaction)
            .where(Reaction.user_id == user_id, Reaction.comment_id == comment_id)
            .returning(Reaction.id)
        )
        deleted_id = await session.scalar(stmt)
        return deleted_id is not None

    async def count_by_comment_ids(
        self,
        comment_ids: set[UUID],
        session: AsyncSession,
    ) -> dict[UUID, int]:
        """Возвращает количество реакций для набора комментариев одним запросом."""
        if not comment_ids:
            return {}
        query = (
            select(Reaction.comment_id, func.count(Reaction.id))
            .where(Reaction.comment_id.in_(comment_ids))
            .group_by(Reaction.comment_id)
        )
        rows = (await session.execute(query)).all()
        return {comment_id: int(count) for comment_id, count in rows}


reaction_repository = PostgresReactionRepository()
