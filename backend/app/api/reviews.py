"""API endpoints для отзывов."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.review import (
    ReviewCreateRequest,
    ReviewListResponse,
    ReviewResponse,
)
from app.services import review_service

router = APIRouter(tags=["reviews"])


@router.post(
    "/api/v1/sessions/{session_id}/review",
    response_model=ReviewResponse,
    status_code=201,
)
async def create_session_review(
    session_id: UUID,
    data: ReviewCreateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await review_service.create_review(
        session_id,
        data,
        current_user,
        db,
    )


@router.get(
    "/api/v1/sessions/{session_id}/review",
    response_model=ReviewResponse,
)
async def read_session_review(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await review_service.get_session_review(session_id, db)


@router.get(
    "/api/v1/reviews/{review_id}",
    response_model=ReviewResponse,
)
async def read_review(
    review_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await review_service.get_review(review_id, db)


@router.get(
    "/api/v1/users/{user_id}/reviews",
    response_model=ReviewListResponse,
)
async def read_user_reviews(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await review_service.list_user_reviews(user_id, db)
