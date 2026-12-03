"""Бизнес-логика публикаций."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.hub_post import HubPost
from app.repositories.catalog_repository import catalog_repository
from app.repositories.post_repository import post_repository
from app.repositories.user_repository import UserRecord, user_repository
from app.schemas.post import PostCreateRequest, PostUpdateRequest
from app.services import metric_service


def _post_item(post: HubPost, user: UserRecord | None, comments_count: int) -> dict:
    return {
        "id": post.id,
        "author": {
            "id": post.author_id,
            "displayName": user.display_name if user else "Неизвестный пользователь",
            "avatarUrl": user.avatar_url if user else None,
        },
        "categoryId": post.category_id,
        "skillId": post.skill_id,
        "title": post.title,
        "content": post.content,
        "status": post.status,
        "commentsCount": comments_count,
        "createdAt": post.created_at,
    }


async def create_post(
    data: PostCreateRequest,
    current_user: UserRecord,
    db: AsyncSession,
) -> dict:
    if await catalog_repository.get_category_by_id(data.categoryId, session=db) is None:
        raise AppError(404, "CATEGORY_NOT_FOUND", "Категория не найдена")

    if data.skillId is not None:
        skill = await catalog_repository.get_skill_by_id(data.skillId, session=db)
        if skill is None or skill.status != "active":
            raise AppError(404, "SKILL_NOT_FOUND", "Навык не найден")
        if skill.category_id != data.categoryId:
            raise AppError(400, "SKILL_CATEGORY_MISMATCH", "Навык не относится к категории")

    post = await post_repository.create(
        author_id=current_user.id,  # всегда из токена, не из тела запроса
        category_id=data.categoryId,
        skill_id=data.skillId,
        title=data.title,
        content=data.content,
        session=db,
    )
    await metric_service.award_karma_for_post(current_user.id, post.id, db)
    await db.commit()
    return _post_item(post, current_user, 0)


async def list_posts(
    category_id: UUID | None,
    skill_id: UUID | None,
    author_id: UUID | None,
    search: str | None,
    limit: int,
    cursor: UUID | None,
    db: AsyncSession,
) -> dict:
    search = search.strip() if search else None
    try:
        posts, next_cursor = await post_repository.list_posts(
            session=db,
            category_id=category_id,
            skill_id=skill_id,
            author_id=author_id,
            search=search or None,
            limit=limit,
            cursor=cursor,
        )
    except ValueError as exc:
        raise AppError(400, "INVALID_CURSOR", "Передан некорректный курсор") from exc

    authors = await user_repository.get_by_ids({post.author_id for post in posts}, session=db)
    counts = await post_repository.count_comments_by_post_ids(
        {post.id for post in posts},
        session=db,
    )
    return {
        "items": [
            _post_item(post, authors.get(post.author_id), counts.get(post.id, 0)) for post in posts
        ],
        "page": {"limit": limit, "nextCursor": next_cursor},
    }


async def get_post(post_id: UUID, db: AsyncSession) -> dict:
    post = await post_repository.get_by_id(post_id, session=db)
    if post is None or post.status != "published":
        raise AppError(404, "POST_NOT_FOUND", "Публикация не найдена")

    category = await catalog_repository.get_category_by_id(post.category_id, session=db)
    skill = (
        await catalog_repository.get_skill_by_id(post.skill_id, session=db)
        if post.skill_id
        else None
    )
    author = await user_repository.get_by_id(post.author_id, session=db)
    counts = await post_repository.count_comments_by_post_ids({post.id}, session=db)
    return {
        **_post_item(post, author, counts.get(post.id, 0)),
        "category": {"id": category.id, "name": category.name} if category else None,
        "tags": [{"id": skill.id, "name": skill.name}] if skill else [],
        "updatedAt": post.updated_at,
    }


async def list_category_posts(
    category_id: UUID,
    skill_id: UUID | None,
    author_id: UUID | None,
    search: str | None,
    limit: int,
    cursor: UUID | None,
    db: AsyncSession,
) -> dict:
    if await catalog_repository.get_category_by_id(category_id, session=db) is None:
        raise AppError(404, "CATEGORY_NOT_FOUND", "Категория не найдена")
    return await list_posts(
        category_id=category_id,
        skill_id=skill_id,
        author_id=author_id,
        search=search,
        limit=limit,
        cursor=cursor,
        db=db,
    )


async def update_post(
    post_id: UUID,
    data: PostUpdateRequest,
    current_user: UserRecord,
    db: AsyncSession,
) -> dict:
    post = await post_repository.get_by_id(post_id, session=db)
    if post is None or post.status != "published":
        raise AppError(404, "POST_NOT_FOUND", "Публикация не найдена")
    if post.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Можно редактировать только свои публикации")

    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise AppError(
            400,
            "EMPTY_POST_UPDATE",
            "Необходимо передать хотя бы одно поле для изменения",
        )
    if "title" in updates and updates["title"] is None:
        raise AppError(400, "INVALID_TITLE", "Заголовок не может быть пустым")
    if "content" in updates and updates["content"] is None:
        raise AppError(400, "INVALID_CONTENT", "Текст публикации не может быть пустым")

    if "skillId" in updates and updates["skillId"] is not None:
        skill = await catalog_repository.get_skill_by_id(updates["skillId"], session=db)
        if skill is None or skill.status != "active":
            raise AppError(404, "SKILL_NOT_FOUND", "Навык не найден")
        if skill.category_id != post.category_id:
            raise AppError(400, "SKILL_CATEGORY_MISMATCH", "Навык не относится к категории")

    post = await post_repository.update_post(post, updates, session=db)
    await db.commit()
    counts = await post_repository.count_comments_by_post_ids({post.id}, session=db)
    return _post_item(post, current_user, counts.get(post.id, 0))


async def delete_post(post_id: UUID, current_user: UserRecord, db: AsyncSession) -> None:
    post = await post_repository.get_by_id(post_id, session=db)
    if post is None or post.status != "published":
        raise AppError(404, "POST_NOT_FOUND", "Публикация не найдена")
    if post.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Можно удалять только свои публикации")
    if not await post_repository.mark_deleted(post_id, current_user.id, session=db):
        raise AppError(404, "POST_NOT_FOUND", "Публикация не найдена")
    await db.commit()
