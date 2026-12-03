"""Pydantic-схемы для приватных диалогов и приглашений."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InvitationCreate(BaseModel):
    """Запрос на отправку приглашения в диалог."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    recipientId: UUID


class InvitationResponse(BaseModel):
    """Информация о приглашении."""

    id: UUID
    senderId: UUID
    recipientId: UUID
    status: str
    createdAt: datetime
    respondedAt: datetime | None = None


class InvitationAcceptedResponse(InvitationResponse):
    """Ответ на принятие приглашения."""

    conversationId: UUID


class MarkAsReadResponse(BaseModel):
    """Результат отметки сообщений прочитанными."""

    success: bool


class MessageCreate(BaseModel):
    """Запрос на отправку сообщения."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    text: str = Field(min_length=1, max_length=10000)


class MessageResponse(BaseModel):
    """Информация о сообщении."""

    id: UUID
    conversationId: UUID
    senderId: UUID
    text: str
    createdAt: datetime
    readAt: datetime | None = None


class ConversationParticipantResponse(BaseModel):
    """Публичная информация о собеседнике."""

    id: UUID
    displayName: str
    avatarUrl: str | None = None


class ConversationResponse(BaseModel):
    """Информация о диалоге."""

    id: UUID
    participant: ConversationParticipantResponse
    lastMessage: MessageResponse | None = None
    unreadCount: int = 0
    createdAt: datetime


class ConversationListResponse(BaseModel):
    """Список диалогов пользователя."""

    items: list[ConversationResponse]


class MessagePageResponse(BaseModel):
    """Информация о пагинации сообщений."""

    limit: int
    nextCursor: str | None = None


class MessageListResponse(BaseModel):
    """История сообщений с курсорной пагинацией."""

    items: list[MessageResponse]
    page: MessagePageResponse
