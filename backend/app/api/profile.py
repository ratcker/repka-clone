"""User profile endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.profile import (
    ProfileResponse,
    ProfileUpdateRequest,
    PublicProfileResponse,
)
from app.services.profile_service import (
    get_my_profile,
    get_public_profile,
    update_my_profile,
)

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me/profile", response_model=ProfileResponse)
async def read_my_profile(
    current_user: UserRecord = Depends(get_current_user),
):
    """Get the current user's full profile."""
    return await get_my_profile(current_user)


@router.patch("/me/profile", response_model=ProfileResponse)
async def edit_my_profile(
    data: ProfileUpdateRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the current user's profile."""
    return await update_my_profile(current_user, data, db)


@router.get("/{userId}", response_model=PublicProfileResponse)
async def read_public_profile(userId: UUID, db: AsyncSession = Depends(get_db)):
    """Get a public profile card by user ID."""
    return await get_public_profile(userId, db)
