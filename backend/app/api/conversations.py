"""API endpoints for private conversations."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.conversation import (
    ConversationListResponse,
    ConversationResponse,
    InvitationAcceptedResponse,
    InvitationCreate,
    InvitationResponse,
    MarkAsReadResponse,
    MessageCreate,
    MessageListResponse,
    MessageResponse,
)
from app.services import conversation_service

router = APIRouter(
    prefix="/api/v1/conversations",
    tags=["conversations"],
)


@router.post(
    "/invitations",
    response_model=InvitationResponse,
    status_code=201,
)
async def send_invitation(
    data: InvitationCreate,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.create_invitation(
        current_user,
        data,
        session,
    )


@router.get(
    "/invitations",
    response_model=list[InvitationResponse],
)
async def read_invitations(
    direction: Literal["incoming", "outgoing"] = "incoming",
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.list_invitations(
        current_user,
        direction,
        session,
    )


@router.post(
    "/invitations/{invitation_id}/accept",
    response_model=InvitationAcceptedResponse,
)
async def accept_invitation(
    invitation_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.accept_invitation(
        invitation_id,
        current_user,
        session,
    )


@router.post(
    "/invitations/{invitation_id}/reject",
    response_model=InvitationResponse,
)
async def reject_invitation(
    invitation_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.reject_invitation(
        invitation_id,
        current_user,
        session,
    )


@router.get(
    "",
    response_model=ConversationListResponse,
)
async def read_conversations(
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.list_conversations(
        current_user,
        session,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
async def read_conversation(
    conversation_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.get_conversation(
        conversation_id,
        current_user,
        session,
    )


@router.get(
    "/{conversation_id}/messages",
    response_model=MessageListResponse,
)
async def read_messages(
    conversation_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    cursor: UUID | None = None,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.list_messages(
        conversation_id,
        current_user,
        limit,
        cursor,
        session,
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=201,
)
async def send_message(
    conversation_id: UUID,
    data: MessageCreate,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.create_message(
        conversation_id,
        current_user,
        data,
        session,
    )


@router.post(
    "/{conversation_id}/read",
    response_model=MarkAsReadResponse,
)
async def mark_as_read(
    conversation_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await conversation_service.mark_conversation_read(
        conversation_id,
        current_user,
        session,
    )
