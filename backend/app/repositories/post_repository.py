"""PostgreSQL-репозиторий публикаций."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.hub_post import HubPost
from app.models.profile import Profile
from app.models.skill_tag import SkillTag


class PostgresPostRepository:
    async def create(
        self,
        author_id: UUID,
        category_id: UUID,
        skill_id: UUID | None,
        title: str,
        content: str,
        session: AsyncSession,
    ) -> HubPost:
        post = HubPost(
            author_id=author_id,
            category_id=category_id,
            skill_id=skill_id,
            title=title,
            content=content,
        )
        session.add(post)
        await session.flush()
        return post

    async def get_by_id(self, post_id: UUID, session: AsyncSession) -> HubPost | None:
        return await session.get(HubPost, post_id)

    async def update_post(
        self,
        post: HubPost,
        updates: dict[str, str | UUID | None],
        session: AsyncSession,
    ) -> HubPost:
        field_mapping = {
            "title": "title",
            "content": "content",
            "skillId": "skill_id",
        }
        for field, value in updates.items():
            if field in field_mapping:
                setattr(post, field_mapping[field], value)
        post.updated_at = datetime.now(UTC)
        await session.flush()
        return post

    async def mark_deleted(
        self,
        post_id: UUID,
        author_id: UUID,
        session: AsyncSession,
    ) -> bool:
        query = (
            update(HubPost)
            .where(
                HubPost.id == post_id,
                HubPost.author_id == author_id,
                HubPost.status == "published",
            )
            .values(status="deleted", updated_at=datetime.now(UTC))
            .returning(HubPost.id)
        )
        deleted_id = await session.scalar(query)
        await session.flush()
        return deleted_id is not None

    async def count_comments_by_post_ids(
        self,
        post_ids: set[UUID],
        session: AsyncSession,
    ) -> dict[UUID, int]:
        if not post_ids:
            return {}
        query = (
            select(Comment.post_id, func.count())
            .where(Comment.post_id.in_(post_ids), Comment.status == "published")
            .group_by(Comment.post_id)
        )
        rows = await session.execute(query)
        return {post_id: count for post_id, count in rows}

    async def list_posts(
        self,
        session: AsyncSession,
        category_id: UUID | None = None,
        skill_id: UUID | None = None,
        author_id: UUID | None = None,
        search: str | None = None,
        limit: int = 20,
        cursor: UUID | None = None,
    ) -> tuple[list[HubPost], str | None]:
        query = (
            select(HubPost)
            .outerjoin(SkillTag, HubPost.skill_id == SkillTag.id)
            .outerjoin(Profile, HubPost.author_id == Profile.user_id)
            .where(HubPost.status == "published")
        )
        if category_id is not None:
            query = query.where(HubPost.category_id == category_id)
        if skill_id is not None:
            query = query.where(HubPost.skill_id == skill_id)
        if author_id is not None:
            query = query.where(HubPost.author_id == author_id)
        if search:
            query = query.where(
                or_(
                    HubPost.title.icontains(search, autoescape=True),
                    HubPost.content.icontains(search, autoescape=True),
                    SkillTag.name.icontains(search, autoescape=True),
                    Profile.display_name.icontains(search, autoescape=True),
                )
            )

        if cursor is not None:
            anchor = await session.scalar(query.where(HubPost.id == cursor))
            if anchor is None:
                raise ValueError("Некорректный cursor")
            query = query.where(
                tuple_(HubPost.created_at, HubPost.id) < (anchor.created_at, anchor.id)
            )
        query = query.order_by(HubPost.created_at.desc(), HubPost.id.desc()).limit(limit + 1)
        posts = list(await session.scalars(query))

        page = posts[:limit]
        return page, str(page[-1].id) if page and len(posts) > limit else None


post_repository = PostgresPostRepository()
