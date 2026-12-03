"""create reactions and metrics tables

Revision ID: 7e1b94f2a8c1
Revises: 6d0ae85c5ffc
Create Date: 2026-11-24 20:47:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7e1b94f2a8c1"
down_revision: str | Sequence[str] | None = "6d0ae85c5ffc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "reactions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("comment_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["comment_id"], ["comments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "comment_id", name="uq_reactions_user_comment"),
    )
    op.create_index(op.f("ix_reactions_comment_id"), "reactions", ["comment_id"], unique=False)
    op.create_index(op.f("ix_reactions_user_id"), "reactions", ["user_id"], unique=False)

    op.create_table(
        "user_skill_metrics",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("skill_tag_id", sa.UUID(), nullable=False),
        sa.Column("hard_skill_score", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("completed_sessions_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("review_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unique_students_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "completed_sessions_count >= 0",
            name="ck_user_skill_metrics_completed_sessions_non_negative",
        ),
        sa.CheckConstraint(
            "review_count >= 0",
            name="ck_user_skill_metrics_review_count_non_negative",
        ),
        sa.CheckConstraint(
            "unique_students_count >= 0",
            name="ck_user_skill_metrics_unique_students_non_negative",
        ),
        sa.ForeignKeyConstraint(["skill_tag_id"], ["skill_tags.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "skill_tag_id"),
    )
    op.create_index(
        op.f("ix_user_skill_metrics_skill_tag_id"),
        "user_skill_metrics",
        ["skill_tag_id"],
        unique=False,
    )

    op.create_table(
        "user_metrics",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("soft_skill_score", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("global_karma", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "global_karma >= 0",
            name="ck_user_metrics_global_karma_non_negative",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "metric_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("metric_type", sa.String(length=20), nullable=False),
        sa.Column("skill_tag_id", sa.UUID(), nullable=True),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=True),
        sa.Column("source_id", sa.UUID(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "metric_type IN ('HARD_SKILL', 'SOFT_SKILL', 'KARMA')",
            name="ck_metric_events_metric_type",
        ),
        sa.CheckConstraint(
            "points > 0",
            name="ck_metric_events_points_positive",
        ),
        sa.CheckConstraint(
            "(metric_type = 'HARD_SKILL' AND skill_tag_id IS NOT NULL) "
            "OR (metric_type IN ('SOFT_SKILL', 'KARMA') AND skill_tag_id IS NULL)",
            name="ck_metric_events_skill_tag_consistency",
        ),
        sa.ForeignKeyConstraint(["skill_tag_id"], ["skill_tags.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_metric_events_type_created_at",
        "metric_events",
        ["metric_type", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_metric_events_user_created_at",
        "metric_events",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "uq_metric_events_idempotency_key",
        "metric_events",
        ["idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        "uq_metric_events_idempotency_key",
        table_name="metric_events",
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )
    op.drop_index("ix_metric_events_user_created_at", table_name="metric_events")
    op.drop_index("ix_metric_events_type_created_at", table_name="metric_events")
    op.drop_table("metric_events")

    op.drop_table("user_metrics")

    op.drop_index(op.f("ix_user_skill_metrics_skill_tag_id"), table_name="user_skill_metrics")
    op.drop_table("user_skill_metrics")

    op.drop_index(op.f("ix_reactions_user_id"), table_name="reactions")
    op.drop_index(op.f("ix_reactions_comment_id"), table_name="reactions")
    op.drop_table("reactions")
