"""Business logic for private conversations and invitations."""

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.conversation import Conversation
from app.models.invitation import ConversationInvitation
from app.models.user import User
from app.repositories.conversation_repository import conversation_repository
from app.repositories.user_repository import UserRecord
from app.schemas.conversation import InvitationCreate, MessageCreate


def _invitation_data(invitation: ConversationInvitation) -> dict:
    return {
        "id": invitation.id,
        "senderId": invitation.sender_id,
        "recipientId": invitation.recipient_id,
        "status": invitation.status,
        "createdAt": invitation.created_at,
        "respondedAt": invitation.updated_at if invitation.status != "pending" else None,
    }


def _message_data(message) -> dict:
    return {
        "id": message.id,
        "conversationId": message.conversation_id,
        "senderId": message.sender_id,
        "text": message.content,
        "createdAt": message.created_at,
        "readAt": message.read_at,
    }


def _participant_data(user: User) -> dict:
    profile = user.profile
    return {
        "id": user.id,
        "displayName": profile.display_name if profile else "",
        "avatarUrl": profile.avatar_url if profile else None,
    }


async def _require_conversation(
    conversation_id: UUID,
    user_id: UUID,
    session: AsyncSession,
) -> Conversation:
    conversation = await conversation_repository.get_conversation(
        conversation_id,
        session,
    )

    if conversation is None:
        raise AppError(
            status_code=404,
            code="CONVERSATION_NOT_FOUND",
            message="Диалог не найден",
        )

    if user_id not in (
        conversation.user1_id,
        conversation.user2_id,
    ):
        raise AppError(
            status_code=403,
            code="CONVERSATION_ACCESS_DENIED",
            message="Нет доступа к этому диалогу",
        )

    return conversation


async def create_invitation(
    user: UserRecord,
    data: InvitationCreate,
    session: AsyncSession,
) -> dict:
    """Send an invitation to another user."""

    if data.recipientId == user.id:
        raise AppError(
            status_code=400,
            code="INVITATION_TO_SELF",
            message="Нельзя отправить приглашение самому себе",
        )

    recipient = await conversation_repository.get_active_user(
        data.recipientId,
        session,
    )

    if recipient is None:
        raise AppError(
            status_code=404,
            code="RECIPIENT_NOT_FOUND",
            message="Получатель не найден",
        )

    existing_conversation = await conversation_repository.get_existing_conversation(
        user.id,
        data.recipientId,
        session,
    )

    if existing_conversation is not None:
        raise AppError(
            status_code=409,
            code="CONVERSATION_ALREADY_EXISTS",
            message="Диалог с этим пользователем уже существует",
        )

    pending_invitation = await conversation_repository.get_pending_invitation(
        user.id,
        data.recipientId,
        session,
    )

    if pending_invitation is not None:
        raise AppError(
            status_code=409,
            code="INVITATION_ALREADY_PENDING",
            message="Между пользователями уже есть ожидающее приглашение",
        )

    invitation = await conversation_repository.create_invitation(
        user.id,
        data.recipientId,
        session,
    )

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()

        constraint_name = getattr(exc.orig, "constraint_name", None)
        if constraint_name is None:
            constraint_name = getattr(
                getattr(exc.orig, "__cause__", None),
                "constraint_name",
                None,
            )

        if constraint_name == "uq_pending_invitation_user_pair":
            raise AppError(
                status_code=409,
                code="INVITATION_ALREADY_PENDING",
                message="Между пользователями уже есть ожидающее приглашение",
            ) from exc

        raise

    return _invitation_data(invitation)


async def list_invitations(
    user: UserRecord,
    direction: str,
    session: AsyncSession,
) -> list[dict]:
    """Return incoming or outgoing invitations."""

    if direction not in ("incoming", "outgoing"):
        raise AppError(
            status_code=400,
            code="INVALID_INVITATION_DIRECTION",
            message="Направление должно быть incoming или outgoing",
        )

    invitations = await conversation_repository.list_invitations(
        user.id,
        direction,
        session,
    )

    return [_invitation_data(item) for item in invitations]


async def accept_invitation(
    invitation_id: UUID,
    user: UserRecord,
    session: AsyncSession,
) -> dict:
    """Accept an invitation and create or return a conversation."""

    invitation = await conversation_repository.get_invitation(
        invitation_id,
        session,
    )

    if invitation is None:
        raise AppError(
            status_code=404,
            code="INVITATION_NOT_FOUND",
            message="Приглашение не найдено",
        )

    if invitation.recipient_id != user.id:
        raise AppError(
            status_code=403,
            code="INVITATION_ACCESS_DENIED",
            message="Нельзя принять чужое приглашение",
        )

    if invitation.status == "rejected":
        raise AppError(
            status_code=409,
            code="INVITATION_ALREADY_REJECTED",
            message="Это приглашение уже отклонено",
        )

    if invitation.status == "pending":
        await conversation_repository.update_invitation_status(
            invitation,
            "accepted",
            session,
        )

    conversation = await conversation_repository.get_or_create_conversation(
        invitation.sender_id,
        invitation.recipient_id,
        session,
    )

    await session.commit()

    return {
        **_invitation_data(invitation),
        "conversationId": conversation.id,
    }


async def reject_invitation(
    invitation_id: UUID,
    user: UserRecord,
    session: AsyncSession,
) -> dict:
    """Reject an incoming invitation."""

    invitation = await conversation_repository.get_invitation(
        invitation_id,
        session,
    )

    if invitation is None:
        raise AppError(
            status_code=404,
            code="INVITATION_NOT_FOUND",
            message="Приглашение не найдено",
        )

    if invitation.recipient_id != user.id:
        raise AppError(
            status_code=403,
            code="INVITATION_ACCESS_DENIED",
            message="Нельзя отклонить чужое приглашение",
        )

    if invitation.status == "accepted":
        raise AppError(
            status_code=409,
            code="INVITATION_ALREADY_ACCEPTED",
            message="Нельзя отклонить уже принятое приглашение",
        )

    if invitation.status == "pending":
        await conversation_repository.update_invitation_status(
            invitation,
            "rejected",
            session,
        )
        await session.commit()

    return _invitation_data(invitation)


async def list_conversations(
    user: UserRecord,
    session: AsyncSession,
) -> dict:
    """Return all conversations belonging to the current user."""

    conversations = await conversation_repository.list_conversations(
        user.id,
        session,
    )

    conversation_ids = [conversation.id for conversation in conversations]

    last_messages, unread_counts = await conversation_repository.get_conversation_summaries(
        conversation_ids,
        user.id,
        session,
    )

    sorted_conversations = sorted(
        conversations,
        key=lambda conv: (
            last_messages[conv.id].created_at if conv.id in last_messages else conv.created_at
        ),
        reverse=True,
    )

    items = []

    for conversation in sorted_conversations:
        other_user = conversation.user2 if conversation.user1_id == user.id else conversation.user1

        last_message = last_messages.get(conversation.id)

        items.append(
            {
                "id": conversation.id,
                "participant": _participant_data(other_user),
                "lastMessage": (_message_data(last_message) if last_message is not None else None),
                "unreadCount": unread_counts.get(conversation.id, 0),
                "createdAt": conversation.created_at,
            }
        )

    return {"items": items}


async def get_conversation(
    conversation_id: UUID,
    user: UserRecord,
    session: AsyncSession,
) -> dict:
    """Return conversation details for one of its participants."""

    conversation = await _require_conversation(
        conversation_id,
        user.id,
        session,
    )

    other_user = conversation.user2 if conversation.user1_id == user.id else conversation.user1

    last_message = await conversation_repository.get_last_message(
        conversation.id,
        session,
    )

    unread_count = await conversation_repository.count_unread(
        conversation.id,
        user.id,
        session,
    )

    return {
        "id": conversation.id,
        "participant": _participant_data(other_user),
        "lastMessage": (_message_data(last_message) if last_message is not None else None),
        "unreadCount": unread_count,
        "createdAt": conversation.created_at,
    }


async def list_messages(
    conversation_id: UUID,
    user: UserRecord,
    limit: int,
    cursor: UUID | None,
    session: AsyncSession,
) -> dict:
    """Return a page of messages from a conversation."""

    await _require_conversation(conversation_id, user.id, session)

    messages = await conversation_repository.list_messages(
        conversation_id,
        limit,
        cursor,
        session,
    )

    if messages is None:
        raise AppError(
            status_code=404,
            code="MESSAGE_CURSOR_NOT_FOUND",
            message="Сообщение для указанного курсора не найдено в этом диалоге",
        )

    has_more = len(messages) > limit
    page_messages = messages[:limit]

    next_cursor = str(page_messages[-1].id) if has_more and page_messages else None

    return {
        "items": [_message_data(message) for message in page_messages],
        "page": {
            "limit": limit,
            "nextCursor": next_cursor,
        },
    }


async def create_message(
    conversation_id: UUID,
    user: UserRecord,
    data: MessageCreate,
    session: AsyncSession,
) -> dict:
    """Send a text message to a conversation."""

    await _require_conversation(conversation_id, user.id, session)

    message_text = data.text

    message = await conversation_repository.create_message(
        conversation_id,
        user.id,
        message_text,
        session,
    )

    await session.commit()
    return _message_data(message)


async def mark_conversation_read(
    conversation_id: UUID,
    user: UserRecord,
    session: AsyncSession,
) -> dict:
    """Mark incoming messages as read."""

    await _require_conversation(conversation_id, user.id, session)

    await conversation_repository.mark_messages_read(
        conversation_id,
        user.id,
        session,
    )

    await session.commit()

    return {"success": True}
