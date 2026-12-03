from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint

from app.models import MetricEvent, Reaction, UserMetric, UserSkillMetric


def test_reactions_and_metrics_tables():
    assert Reaction.__tablename__ == "reactions"
    assert UserSkillMetric.__tablename__ == "user_skill_metrics"
    assert UserMetric.__tablename__ == "user_metrics"
    assert MetricEvent.__tablename__ == "metric_events"


def test_reaction_columns_and_unique_constraint():
    columns = set(Reaction.__table__.columns.keys())
    assert columns == {"id", "user_id", "comment_id", "created_at"}

    unique_constraints = {
        constraint.name
        for constraint in Reaction.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert "uq_reactions_user_comment" in unique_constraints


def test_user_skill_metric_columns_and_primary_key():
    columns = set(UserSkillMetric.__table__.columns.keys())
    assert columns == {
        "user_id",
        "skill_tag_id",
        "hard_skill_score",
        "completed_sessions_count",
        "review_count",
        "unique_students_count",
        "updated_at",
    }

    pk_columns = [column.name for column in UserSkillMetric.__table__.primary_key.columns]
    assert pk_columns == ["user_id", "skill_tag_id"]


def test_user_metric_columns_and_primary_key():
    columns = set(UserMetric.__table__.columns.keys())
    assert columns == {
        "user_id",
        "soft_skill_score",
        "global_karma",
        "updated_at",
    }

    pk_columns = [column.name for column in UserMetric.__table__.primary_key.columns]
    assert pk_columns == ["user_id"]


def test_metric_event_columns_and_indexes():
    columns = set(MetricEvent.__table__.columns.keys())
    assert columns == {
        "id",
        "user_id",
        "metric_type",
        "skill_tag_id",
        "event_type",
        "points",
        "source_type",
        "source_id",
        "idempotency_key",
        "created_at",
    }

    indexes = {index.name: index for index in MetricEvent.__table__.indexes}
    assert "ix_metric_events_user_created_at" in indexes
    assert "ix_metric_events_type_created_at" in indexes
    assert "uq_metric_events_idempotency_key" in indexes
    assert indexes["uq_metric_events_idempotency_key"].unique is True


def test_reactions_and_metrics_checks():
    expected = {
        UserSkillMetric: {
            "ck_user_skill_metrics_completed_sessions_non_negative",
            "ck_user_skill_metrics_review_count_non_negative",
            "ck_user_skill_metrics_unique_students_non_negative",
        },
        UserMetric: {"ck_user_metrics_global_karma_non_negative"},
        MetricEvent: {
            "ck_metric_events_metric_type",
            "ck_metric_events_points_positive",
            "ck_metric_events_skill_tag_consistency",
        },
    }

    for model, required_names in expected.items():
        existing = {
            constraint.name
            for constraint in model.__table__.constraints
            if isinstance(constraint, CheckConstraint)
        }
        assert required_names <= existing


def test_reactions_and_metrics_foreign_keys():
    expected = {
        Reaction: 2,
        UserSkillMetric: 2,
        UserMetric: 1,
        MetricEvent: 2,
    }

    for model, count in expected.items():
        foreign_keys = [
            constraint
            for constraint in model.__table__.constraints
            if isinstance(constraint, ForeignKeyConstraint)
        ]
        assert len(foreign_keys) == count
