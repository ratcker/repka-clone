from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, desc, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.comment import Comment
    from app.models.skill_tag import SkillTag
    from app.models.user import User


class HubPost(TimestampMixin, Base):
    """Модель публикации в тематическом хабе MentorProof."""

    __tablename__ = "hub_posts"
    __table_args__ = (
        Index("ix_hub_posts_category_id_created_at", "category_id", "created_at"),
        Index(
            "ix_hub_posts_published_feed",
            desc("created_at"),
            desc("id"),
            postgresql_where=text("status = 'published'"),
        ),
        CheckConstraint(
            "status IN ('published', 'hidden', 'deleted', 'under_review')",
            name="ck_hub_posts_valid_status",
        ),
        CheckConstraint("length(trim(title)) > 0", name="ck_hub_posts_title_not_blank"),
        CheckConstraint("length(trim(content)) > 0", name="ck_hub_posts_content_not_blank"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    author_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
    )

    skill_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_tags.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="published",
        server_default="published",
    )

    author: Mapped["User"] = relationship(
        "User",
        back_populates="posts",
    )

    category: Mapped["Category"] = relationship(
        "Category",
        back_populates="posts",
    )

    skill: Mapped["SkillTag | None"] = relationship(
        "SkillTag",
        back_populates="posts",
    )

    comments: Mapped[list["Comment"]] = relationship(
        "Comment",
        back_populates="post",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
