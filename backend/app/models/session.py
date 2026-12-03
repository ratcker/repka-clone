from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.conversation import Conversation
    from app.models.review import Review
    from app.models.skill_tag import SkillTag
    from app.models.user import User


class Session(Base):
    """Учебная сессия между наставником и студентом."""

    __tablename__ = "sessions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    mentor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    student_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    skill_tag_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_tags.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    conversation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    topic: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="proposed",
        server_default="proposed",
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_by_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    dispute_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    disputed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    mentor: Mapped["User"] = relationship(
        "User",
        foreign_keys=[mentor_id],
    )

    student: Mapped["User"] = relationship(
        "User",
        foreign_keys=[student_id],
    )

    skill_tag: Mapped["SkillTag"] = relationship(
        "SkillTag",
    )

    conversation: Mapped["Conversation | None"] = relationship(
        "Conversation",
    )

    review: Mapped["Review | None"] = relationship(
        "Review",
        back_populates="session",
        uselist=False,
    )

    __table_args__ = (
        CheckConstraint(
            "mentor_id <> student_id",
            name="ck_sessions_different_users",
        ),
        CheckConstraint(
            "length(trim(topic)) > 0",
            name="ck_sessions_topic_not_blank",
        ),
        CheckConstraint(
            "status IN ('proposed', 'agreed', 'in_progress', "
            "'completed', 'under_review', 'cancelled', 'rejected')",
            name="ck_sessions_valid_status",
        ),
        CheckConstraint(
            "started_at IS NULL OR ended_at IS NULL OR ended_at >= started_at",
            name="ck_sessions_valid_time_range",
        ),
        Index(
            "ix_sessions_status_created_at",
            "status",
            "created_at",
        ),
    )
