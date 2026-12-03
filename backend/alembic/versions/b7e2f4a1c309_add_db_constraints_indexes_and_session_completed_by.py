"""add db constraints indexes and session completed_by_id

Revision ID: b7e2f4a1c309
Revises: 9a4c1d2e8f01
Create Date: 2026-11-29 14:50:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e2f4a1c309"
down_revision: str | Sequence[str] | None = "9a4c1d2e8f01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # users
    op.create_check_constraint(
        "ck_users_valid_role",
        "users",
        "role IN ('user', 'expert', 'moderator', 'admin')",
    )
    op.create_check_constraint(
        "ck_users_valid_status",
        "users",
        "status IN ('active', 'restricted', 'suspended', 'deleted')",
    )
    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )

    # categories
    op.create_check_constraint(
        "ck_categories_no_self_parent",
        "categories",
        "parent_id IS NULL OR parent_id <> id",
    )

    # skill_tags
    op.create_check_constraint(
        "ck_skill_tags_valid_status",
        "skill_tags",
        "status IN ('active', 'hidden')",
    )

    # hub_posts
    op.create_index(
        "ix_hub_posts_published_feed",
        "hub_posts",
        [sa.text("created_at DESC"), sa.text("id DESC")],
        unique=False,
        postgresql_where=sa.text("status = 'published'"),
    )
    op.create_check_constraint(
        "ck_hub_posts_valid_status",
        "hub_posts",
        "status IN ('published', 'hidden', 'deleted', 'under_review')",
    )
    op.create_check_constraint(
        "ck_hub_posts_title_not_blank",
        "hub_posts",
        "length(trim(title)) > 0",
    )
    op.create_check_constraint(
        "ck_hub_posts_content_not_blank",
        "hub_posts",
        "length(trim(content)) > 0",
    )

    # comments
    op.create_check_constraint(
        "ck_comments_valid_status",
        "comments",
        "status IN ('published', 'hidden', 'deleted', 'under_review')",
    )
    op.create_check_constraint(
        "ck_comments_content_not_blank",
        "comments",
        "length(trim(content)) > 0",
    )
    op.create_check_constraint(
        "ck_comments_no_self_parent",
        "comments",
        "parent_id IS NULL OR parent_id <> id",
    )

    # messages
    op.create_index(
        "ix_messages_unread_by_conversation",
        "messages",
        ["conversation_id", "sender_id"],
        unique=False,
        postgresql_where=sa.text("read_at IS NULL"),
    )

    # sessions
    op.add_column("sessions", sa.Column("completed_by_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_sessions_completed_by_id_users",
        "sessions",
        "users",
        ["completed_by_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_sessions_completed_by_id"),
        "sessions",
        ["completed_by_id"],
        unique=False,
    )
    op.create_check_constraint(
        "ck_sessions_valid_time_range",
        "sessions",
        "started_at IS NULL OR ended_at IS NULL OR ended_at >= started_at",
    )
    op.create_index(
        "ix_sessions_status_created_at",
        "sessions",
        ["status", "created_at"],
        unique=False,
    )

    # metrics
    op.create_check_constraint(
        "ck_user_metrics_soft_skill_range",
        "user_metrics",
        "soft_skill_score IS NULL OR (soft_skill_score >= 1 AND soft_skill_score <= 5)",
    )
    op.create_check_constraint(
        "ck_user_skill_metrics_hard_skill_range",
        "user_skill_metrics",
        "hard_skill_score IS NULL OR (hard_skill_score >= 1 AND hard_skill_score <= 5)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "ck_user_skill_metrics_hard_skill_range",
        "user_skill_metrics",
        type_="check",
    )
    op.drop_constraint("ck_user_metrics_soft_skill_range", "user_metrics", type_="check")

    op.drop_index("ix_sessions_status_created_at", table_name="sessions")
    op.drop_constraint("ck_sessions_valid_time_range", "sessions", type_="check")
    op.drop_index(op.f("ix_sessions_completed_by_id"), table_name="sessions")
    op.drop_constraint("fk_sessions_completed_by_id_users", "sessions", type_="foreignkey")
    op.drop_column("sessions", "completed_by_id")

    op.drop_index(
        "ix_messages_unread_by_conversation",
        table_name="messages",
        postgresql_where=sa.text("read_at IS NULL"),
    )

    op.drop_constraint("ck_comments_no_self_parent", "comments", type_="check")
    op.drop_constraint("ck_comments_content_not_blank", "comments", type_="check")
    op.drop_constraint("ck_comments_valid_status", "comments", type_="check")

    op.drop_constraint("ck_hub_posts_content_not_blank", "hub_posts", type_="check")
    op.drop_constraint("ck_hub_posts_title_not_blank", "hub_posts", type_="check")
    op.drop_constraint("ck_hub_posts_valid_status", "hub_posts", type_="check")
    op.drop_index(
        "ix_hub_posts_published_feed",
        table_name="hub_posts",
        postgresql_where=sa.text("status = 'published'"),
    )

    op.drop_constraint("ck_skill_tags_valid_status", "skill_tags", type_="check")
    op.drop_constraint("ck_categories_no_self_parent", "categories", type_="check")

    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_constraint("ck_users_valid_status", "users", type_="check")
    op.drop_constraint("ck_users_valid_role", "users", type_="check")
