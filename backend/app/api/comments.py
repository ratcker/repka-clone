"""Эндпоинты комментариев к публикациям."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.comment import (
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    CommentUpdateRequest,
)
from app.schemas.reaction import ReactionResponse
from app.services import comment_service, reaction_service

router = APIRouter(prefix="/api/v1", tags=["comments"])


@router.get("/posts/{postId}/comments", response_model=CommentListResponse)
async def read_comments(postId: UUID, db: AsyncSession = Depends(get_db)):
    """Список комментариев публикации с данными авторов."""
    return await comment_service.list_comments(postId, db)


@router.post(
    "/posts/{postId}/comments",
    response_model=CommentResponse,
    status_code=201,
)
async def create_comment(
    postId: UUID,
    data: CommentCreateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Добавить комментарий или ответ (parentId). Автор берётся из токена."""
    return await comment_service.create_comment(postId, data, current_user, db)


@router.patch("/comments/{commentId}", response_model=CommentResponse)
async def update_comment(
    commentId: UUID,
    data: CommentUpdateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Изменить свой комментарий."""
    return await comment_service.update_comment(commentId, data, current_user, db)


@router.delete("/comments/{commentId}", status_code=204)
async def delete_comment(
    commentId: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Удалить свой комментарий."""
    await comment_service.delete_comment(commentId, current_user, db)
    return Response(status_code=204)


@router.post(
    "/comments/{commentId}/reactions",
    response_model=ReactionResponse,
    status_code=201,
)
async def add_comment_reaction(
    commentId: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Поставить положительную реакцию на комментарий."""
    return await reaction_service.add_reaction(commentId, current_user, db)


@router.delete("/comments/{commentId}/reactions", status_code=204)
async def remove_comment_reaction(
    commentId: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Снять свою реакцию с комментария."""
    await reaction_service.remove_reaction(commentId, current_user, db)
    return Response(status_code=204)
