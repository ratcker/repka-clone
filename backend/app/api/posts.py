"""Эндпоинты ленты публикаций."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.post import (
    PostCreateRequest,
    PostDetailResponse,
    PostListResponse,
    PostResponse,
    PostUpdateRequest,
)
from app.services import post_service

router = APIRouter(prefix="/api/v1/posts", tags=["posts"])


@router.get("", response_model=PostListResponse)
async def read_posts(
    categoryId: UUID | None = Query(default=None),
    skillId: UUID | None = Query(default=None),
    authorId: UUID | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Общая лента публикаций с фильтрами, поиском и пагинацией."""
    return await post_service.list_posts(
        category_id=categoryId,
        skill_id=skillId,
        author_id=authorId,
        search=search,
        limit=limit,
        cursor=cursor,
        db=db,
    )


@router.post("", response_model=PostResponse, status_code=201)
async def create_post(
    data: PostCreateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Создать публикацию (автор берётся из токена)."""
    return await post_service.create_post(data, current_user, db)


@router.get("/{postId}", response_model=PostDetailResponse)
async def read_post(postId: UUID, db: AsyncSession = Depends(get_db)):
    """Получить публикацию с тегами и данными автора."""
    return await post_service.get_post(postId, db)


@router.patch("/{postId}", response_model=PostResponse)
async def update_post(
    postId: UUID,
    data: PostUpdateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Изменить свою публикацию."""
    return await post_service.update_post(postId, data, current_user, db)


@router.delete("/{postId}", status_code=204)
async def delete_post(
    postId: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Удалить свою публикацию."""
    await post_service.delete_post(postId, current_user, db)
    return Response(status_code=204)
