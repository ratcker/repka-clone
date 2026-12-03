from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.hub_post import HubPost


class SkillTag(TimestampMixin, Base):
    """Модель профессионального навыка (тега) MentorProof."""

    __tablename__ = "skill_tags"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default="active",
    )

    category: Mapped["Category"] = relationship(
        "Category",
        back_populates="skills",
    )

    posts: Mapped[list["HubPost"]] = relationship(
        "HubPost",
        back_populates="skill",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'hidden')",
            name="ck_skill_tags_valid_status",
        ),
    )
