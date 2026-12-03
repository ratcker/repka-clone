"""Бизнес-логика комментариев."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.hub_post import HubPost
from app.repositories.comment_repository import comment_repository
from app.repositories.post_repository import post_repository
from app.repositories.reaction_repository import reaction_repository
from app.repositories.user_repository import UserRecord, user_repository
from app.schemas.comment import CommentCreateRequest, CommentUpdateRequest
from app.services import metric_service


async def _ensure_post(post_id: UUID, db: AsyncSession) -> HubPost:
    post = await post_repository.get_by_id(post_id, session=db)
    if post is None or post.status != "published":
        raise AppError(404, "POST_NOT_FOUND", "Публикация не найдена")
    return post


async def list_comments(post_id: UUID, db: AsyncSession) -> dict:
    await _ensure_post(post_id, db)
    comments = await comment_repository.list_by_post(post_id, session=db)
    published_ids = {comment.id for comment in comments if comment.status == "published"}
    authors = await user_repository.get_by_ids(
        {comment.author_id for comment in comments if comment.status == "published"},
        session=db,
    )
    reaction_counts = await reaction_repository.count_by_comment_ids(published_ids, session=db)
    items = []
    for comment in comments:
        author = None
        if comment.status == "published":
            user = authors.get(comment.author_id)
            author = {
                "id": comment.author_id,
                "displayName": user.display_name if user else "Неизвестный пользователь",
                "avatarUrl": user.avatar_url if user else None,
            }
        items.append(
            {
                "id": comment.id,
                "postId": comment.post_id,
                "parentId": comment.parent_id,
                "author": author,
                "content": comment.content if comment.status == "published" else None,
                "status": comment.status,
                "reactionsCount": (
                    reaction_counts.get(comment.id, 0) if comment.status == "published" else 0
                ),
                "createdAt": comment.created_at,
            }
        )
    return {"items": items}


async def create_comment(
    post_id: UUID,
    data: CommentCreateRequest,
    current_user: UserRecord,
    db: AsyncSession,
) -> dict:
    post = await _ensure_post(post_id, db)

    if data.parentId is not None:
        parent = await comment_repository.get_by_id(data.parentId, session=db)
        if parent is None or parent.post_id != post_id or parent.status != "published":
            raise AppError(404, "PARENT_COMMENT_NOT_FOUND", "Родительский комментарий не найден")

    comment = await comment_repository.create(
        post_id=post_id,
        author_id=current_user.id,  # всегда из токена, не из тела запроса
        parent_id=data.parentId,
        content=data.content,
        session=db,
    )
    if post.author_id != current_user.id:
        await metric_service.award_karma_for_comment(current_user.id, comment.id, db)
    await db.commit()
    return {
        "id": comment.id,
        "postId": comment.post_id,
        "authorId": comment.author_id,
        "parentId": comment.parent_id,
        "content": comment.content,
        "reactionsCount": 0,
        "createdAt": comment.created_at,
    }


async def delete_comment(
    comment_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> None:
    comment = await comment_repository.get_by_id(comment_id, session=db)
    if comment is None or comment.status != "published":
        raise AppError(404, "COMMENT_NOT_FOUND", "Комментарий не найден")
    if comment.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Можно удалять только свои комментарии")
    if not await comment_repository.mark_deleted(comment_id, current_user.id, session=db):
        raise AppError(404, "COMMENT_NOT_FOUND", "Комментарий не найден")
    await db.commit()


async def update_comment(
    comment_id: UUID,
    data: CommentUpdateRequest,
    current_user: UserRecord,
    db: AsyncSession,
) -> dict:
    comment = await comment_repository.get_by_id(comment_id, session=db)
    if comment is None or comment.status != "published":
        raise AppError(404, "COMMENT_NOT_FOUND", "Комментарий не найден")
    if comment.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Можно редактировать только свои комментарии")

    comment = await comment_repository.update_content(comment, data.content, session=db)
    reaction_counts = await reaction_repository.count_by_comment_ids({comment.id}, session=db)
    await db.commit()
    return {
        "id": comment.id,
        "postId": comment.post_id,
        "authorId": comment.author_id,
        "parentId": comment.parent_id,
        "content": comment.content,
        "reactionsCount": reaction_counts.get(comment.id, 0),
        "createdAt": comment.created_at,
    }
