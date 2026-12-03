"""PostgreSQL-репозиторий комментариев."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment


class PostgresCommentRepository:
    async def create(
        self,
        post_id: UUID,
        author_id: UUID,
        parent_id: UUID | None,
        content: str,
        session: AsyncSession,
    ) -> Comment:
        comment = Comment(
            post_id=post_id,
            author_id=author_id,
            parent_id=parent_id,
            content=content,
        )
        session.add(comment)
        await session.flush()
        return comment

    async def get_by_id(self, comment_id: UUID, session: AsyncSession) -> Comment | None:
        return await session.get(Comment, comment_id)

    async def update_content(
        self,
        comment: Comment,
        content: str,
        session: AsyncSession,
    ) -> Comment:
        comment.content = content
        comment.updated_at = datetime.now(UTC)
        await session.flush()
        return comment

    async def list_by_post(self, post_id: UUID, session: AsyncSession) -> list[Comment]:
        """Живые комментарии и их удалённые предки в хронологическом порядке."""
        query = (
            select(Comment)
            .where(Comment.post_id == post_id, Comment.status.in_(("published", "deleted")))
            .order_by(Comment.created_at, Comment.id)
        )
        comments = list(await session.scalars(query))
        by_id = {comment.id: comment for comment in comments}
        published = [comment for comment in comments if comment.status == "published"]
        visible = {comment.id for comment in published}
        for comment in published:
            parent_id = comment.parent_id
            while parent_id is not None and parent_id not in visible:
                parent = by_id.get(parent_id)
                if parent is None or parent.status != "deleted":
                    break
                visible.add(parent.id)
                parent_id = parent.parent_id
        return [comment for comment in comments if comment.id in visible]

    async def mark_deleted(
        self,
        comment_id: UUID,
        author_id: UUID,
        session: AsyncSession,
    ) -> bool:
        query = (
            update(Comment)
            .where(
                Comment.id == comment_id,
                Comment.author_id == author_id,
                Comment.status == "published",
            )
            .values(status="deleted")
            .returning(Comment.id)
        )
        deleted_id = await session.scalar(query)
        await session.flush()
        return deleted_id is not None


comment_repository = PostgresCommentRepository()
