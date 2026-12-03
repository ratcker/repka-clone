from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.skill_tag import SkillTag
    from app.models.user import User


class UserSkillMetric(Base):
    """Агрегированные показатели Hard Skills пользователя по конкретному навыку."""

    __tablename__ = "user_skill_metrics"

    __table_args__ = (
        CheckConstraint(
            "completed_sessions_count >= 0",
            name="ck_user_skill_metrics_completed_sessions_non_negative",
        ),
        CheckConstraint(
            "review_count >= 0",
            name="ck_user_skill_metrics_review_count_non_negative",
        ),
        CheckConstraint(
            "unique_students_count >= 0",
            name="ck_user_skill_metrics_unique_students_non_negative",
        ),
        CheckConstraint(
            "hard_skill_score IS NULL OR (hard_skill_score >= 1 AND hard_skill_score <= 5)",
            name="ck_user_skill_metrics_hard_skill_range",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    skill_tag_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_tags.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
        index=True,
    )

    hard_skill_score: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    completed_sessions_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    review_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    unique_students_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
    )

    skill_tag: Mapped["SkillTag"] = relationship(
        "SkillTag",
        foreign_keys=[skill_tag_id],
    )
