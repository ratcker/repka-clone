from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.review import Review


class ReviewScore(Base):
    """Оценка учебной сессии по определённому критерию."""

    __tablename__ = "review_scores"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    review_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    criterion_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    value: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    review: Mapped["Review"] = relationship(
        "Review",
        back_populates="scores",
    )

    __table_args__ = (
        CheckConstraint(
            "value BETWEEN 1 AND 5",
            name="ck_review_scores_value_range",
        ),
        CheckConstraint(
            "criterion_code IN ('knowledge', 'communication', 'effectiveness')",
            name="ck_review_scores_valid_criterion",
        ),
        UniqueConstraint(
            "review_id",
            "criterion_code",
            name="uq_review_scores_review_criterion",
        ),
    )
