"""Схемы комментариев."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.post import PostAuthorResponse


class CommentCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=5000)
    parentId: UUID | None = None


class CommentUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    content: str = Field(min_length=1, max_length=5000)


class CommentResponse(BaseModel):
    id: UUID
    postId: UUID
    authorId: UUID
    parentId: UUID | None
    content: str
    reactionsCount: int
    createdAt: datetime


class CommentListItemResponse(BaseModel):
    id: UUID
    postId: UUID
    parentId: UUID | None
    author: PostAuthorResponse | None = None
    content: str | None = None
    status: Literal["published", "deleted"]
    reactionsCount: int
    createdAt: datetime


class CommentListResponse(BaseModel):
    items: list[CommentListItemResponse]
