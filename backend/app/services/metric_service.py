"""Бизнес-логика расчёта репутации: Hard Skills, Soft Skills и Karma."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models.user_skill_metric import UserSkillMetric
from app.repositories.catalog_repository import catalog_repository
from app.repositories.metric_repository import metric_repository
from app.repositories.user_repository import user_repository

_SOFT_SKILLS_DESCRIPTION = "Среднее арифметическое критерия Коммуникация"


async def _ensure_active_user(user_id: UUID, db: AsyncSession) -> None:
    user = await user_repository.get_by_id(user_id, session=db)
    if user is None or user.status != "active":
        raise AppError(404, "USER_NOT_FOUND", "Пользователь не найден")


def _format_hard_skill(metric: UserSkillMetric, skill_name: str) -> dict:
    average_score = (
        round(float(metric.hard_skill_score), 2)
        if metric.hard_skill_score is not None
        and metric.review_count >= settings.MIN_REVIEWS_FOR_SCORE
        else None
    )
    return {
        "skillId": metric.skill_tag_id,
        "skillName": skill_name,
        "completedSessionsCount": metric.completed_sessions_count,
        "uniqueLearnersCount": metric.unique_students_count,
        "reviewsCount": metric.review_count,
        "averageScore": average_score,
        "status": "available" if average_score is not None else "insufficient_data",
    }


async def award_karma_for_post(user_id: UUID, post_id: UUID, db: AsyncSession) -> bool:
    """Начисляет Karma автору за создание публикации."""
    return await metric_repository.record_karma_event(
        user_id=user_id,
        event_type="POST_CREATED",
        points=settings.KARMA_POST_CREATED,
        source_type="post",
        source_id=post_id,
        idempotency_key=f"post:{post_id}",
        session=db,
    )


async def award_karma_for_comment(user_id: UUID, comment_id: UUID, db: AsyncSession) -> bool:
    """Начисляет Karma автору за написание комментария."""
    return await metric_repository.record_karma_event(
        user_id=user_id,
        event_type="COMMENT_CREATED",
        points=settings.KARMA_COMMENT_CREATED,
        source_type="comment",
        source_id=comment_id,
        idempotency_key=f"comment:{comment_id}",
        session=db,
    )


async def award_karma_for_comment_reaction(
    author_id: UUID,
    reactor_id: UUID,
    comment_id: UUID,
    db: AsyncSession,
) -> bool:
    """Идемпотентно начисляет Karma автору за реакцию пользователя на комментарий."""
    return await metric_repository.record_karma_event(
        user_id=author_id,
        event_type="COMMENT_REACTION_RECEIVED",
        points=settings.KARMA_COMMENT_REACTION_RECEIVED,
        source_type="comment",
        source_id=comment_id,
        idempotency_key=f"reaction:{reactor_id}:{comment_id}",
        session=db,
    )


async def recalculate_hard_skill(
    user_id: UUID,
    skill_id: UUID,
    db: AsyncSession,
) -> UserSkillMetric:
    """Пересчитывает Hard Skills ментора по конкретному навыку."""
    return await metric_repository.recalculate_hard_skill(user_id, skill_id, session=db)


async def recalculate_soft_skill(user_id: UUID, db: AsyncSession) -> None:
    """Пересчитывает Soft Skills ментора по всем завершённым сессиям."""
    await metric_repository.recalculate_soft_skill(user_id, session=db)


async def recalculate_mentor_metrics(user_id: UUID, skill_id: UUID, db: AsyncSession) -> None:
    """Пересчитывает Hard Skills по навыку и общий показатель Soft Skills ментора."""
    await metric_repository.recalculate_hard_skill(user_id, skill_id, session=db)
    await metric_repository.recalculate_soft_skill(user_id, session=db)


async def get_user_metrics(user_id: UUID, db: AsyncSession) -> dict:
    """Возвращает сводку всех репутационных показателей пользователя."""
    await _ensure_active_user(user_id, db)

    user_metric = await metric_repository.get_user_metric(user_id, session=db)
    skill_rows = await metric_repository.list_user_skill_metrics(user_id, session=db)
    completed_sessions, reviews_count = await metric_repository.get_session_review_totals(
        user_id,
        session=db,
    )
    unique_learners = await metric_repository.get_unique_learners_count(
        user_id,
        session=db,
    )

    soft_value = (
        round(float(user_metric.soft_skill_score), 2)
        if user_metric is not None
        and user_metric.soft_skill_score is not None
        and reviews_count >= settings.MIN_REVIEWS_FOR_SCORE
        else None
    )

    return {
        "userId": user_id,
        "completedSessionsCount": completed_sessions,
        "uniqueLearnersCount": unique_learners,
        "reviewsCount": reviews_count,
        "softSkills": {
            "value": soft_value,
            "status": "available" if soft_value is not None else "insufficient_data",
            "description": _SOFT_SKILLS_DESCRIPTION,
        },
        "karma": user_metric.global_karma if user_metric is not None else 0,
        "hardSkills": [_format_hard_skill(metric, skill_name) for metric, skill_name in skill_rows],
    }


async def get_user_skills(user_id: UUID, db: AsyncSession) -> dict:
    """Возвращает список практикуемых навыков пользователя с их статистикой."""
    await _ensure_active_user(user_id, db)
    skill_rows = await metric_repository.list_user_skill_metrics(user_id, session=db)
    return {
        "userId": user_id,
        "items": [_format_hard_skill(metric, skill_name) for metric, skill_name in skill_rows],
    }


async def get_user_skill_metrics(user_id: UUID, skill_id: UUID, db: AsyncSession) -> dict:
    """Возвращает детальную статистику пользователя по конкретному навыку."""
    await _ensure_active_user(user_id, db)

    skill = await catalog_repository.get_skill_by_id(skill_id, session=db)
    if skill is None:
        raise AppError(404, "SKILL_NOT_FOUND", "Навык не найден")

    row = await metric_repository.get_user_skill_metric(user_id, skill_id, session=db)
    if row is None:
        return {
            "skillId": skill.id,
            "skillName": skill.name,
            "completedSessionsCount": 0,
            "uniqueLearnersCount": 0,
            "reviewsCount": 0,
            "averageScore": None,
            "status": "insufficient_data",
        }

    metric, skill_name = row
    return _format_hard_skill(metric, skill_name)
