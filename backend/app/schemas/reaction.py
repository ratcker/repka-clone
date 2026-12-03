"""Pydantic-схемы реакций на комментарии."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ReactionResponse(BaseModel):
    """Ответ API при постановке реакции на комментарий."""

    commentId: UUID
    userId: UUID
    createdAt: datetime
