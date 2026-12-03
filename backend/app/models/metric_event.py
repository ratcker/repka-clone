from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.skill_tag import SkillTag
    from app.models.user import User


class MetricEvent(Base):
    """Журнал событий изменения показателей Hard Skills, Soft Skills и Karma."""

    __tablename__ = "metric_events"

    __table_args__ = (
        CheckConstraint(
            "metric_type IN ('HARD_SKILL', 'SOFT_SKILL', 'KARMA')",
            name="ck_metric_events_metric_type",
        ),
        CheckConstraint(
            "points > 0",
            name="ck_metric_events_points_positive",
        ),
        CheckConstraint(
            "(metric_type = 'HARD_SKILL' AND skill_tag_id IS NOT NULL) "
            "OR (metric_type IN ('SOFT_SKILL', 'KARMA') AND skill_tag_id IS NULL)",
            name="ck_metric_events_skill_tag_consistency",
        ),
        Index(
            "ix_metric_events_user_created_at",
            "user_id",
            "created_at",
        ),
        Index(
            "ix_metric_events_type_created_at",
            "metric_type",
            "created_at",
        ),
        Index(
            "uq_metric_events_idempotency_key",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    metric_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    skill_tag_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_tags.id", ondelete="CASCADE"),
        nullable=True,
    )

    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    source_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    source_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )

    idempotency_key: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
    )

    skill_tag: Mapped["SkillTag | None"] = relationship(
        "SkillTag",
        foreign_keys=[skill_tag_id],
    )
