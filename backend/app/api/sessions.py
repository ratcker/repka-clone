"""API endpoints for learning sessions lifecycle."""

from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.session import (
    SessionCompleteRequest,
    SessionCreate,
    SessionDisputeRequest,
    SessionListResponse,
    SessionResponse,
    SessionRoleFilter,
    SessionStatus,
)
from app.services import session_service

router = APIRouter(
    prefix="/api/v1/sessions",
    tags=["sessions"],
)


@router.post(
    "",
    response_model=SessionResponse,
    status_code=201,
)
async def create_session(
    data: SessionCreate,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.create_session(current_user, data, db)


@router.get(
    "",
    response_model=SessionListResponse,
)
async def list_sessions(
    role: SessionRoleFilter | None = None,
    status: SessionStatus | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    cursor: UUID | None = None,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.list_sessions(
        current_user,
        role,
        status,
        limit,
        offset,
        db,
        cursor=cursor,
    )


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
)
async def get_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.get_session(session_id, current_user, db)


@router.post(
    "/{session_id}/accept",
    response_model=SessionResponse,
)
async def accept_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.accept_session(session_id, current_user, db)


@router.post(
    "/{session_id}/reject",
    response_model=SessionResponse,
)
async def reject_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.reject_session(session_id, current_user, db)


@router.post(
    "/{session_id}/cancel",
    response_model=SessionResponse,
)
async def cancel_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.cancel_session(session_id, current_user, db)


@router.post(
    "/{session_id}/start",
    response_model=SessionResponse,
)
async def start_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.start_session(session_id, current_user, db)


@router.post(
    "/{session_id}/complete",
    response_model=SessionResponse,
)
async def complete_session(
    session_id: UUID,
    data: SessionCompleteRequest | None = Body(default=None),
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.complete_session(session_id, current_user, data, db)


@router.post(
    "/{session_id}/dispute",
    response_model=SessionResponse,
)
async def dispute_session(
    session_id: UUID,
    data: SessionDisputeRequest,
    current_user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await session_service.dispute_session(session_id, current_user, data, db)
