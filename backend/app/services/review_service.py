"""Бизнес-логика отзывов об учебных сессиях."""

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.repositories.review_repository import review_repository
from app.repositories.user_repository import UserRecord
from app.schemas.review import ReviewCreateRequest
from app.services import metric_service


def _review_data(review, session) -> dict:
    """Преобразует отзыв и оценки в формат API."""
    scores = {score.criterion_code: score.value for score in review.scores}
    required = ("knowledge", "communication", "effectiveness")
    if any(code not in scores for code in required):
        raise AppError(
            500,
            "INCOMPLETE_REVIEW_SCORES",
            "В отзыве отсутствуют обязательные оценки",
        )

    reviewer_user = review.__dict__.get("reviewer") or session.__dict__.get("student")
    author = None
    if reviewer_user is not None:
        profile = reviewer_user.__dict__.get("profile")
        author = {
            "id": reviewer_user.id,
            "displayName": (
                profile.display_name
                if profile is not None and profile.display_name
                else "Пользователь"
            ),
            "avatarUrl": profile.avatar_url if profile is not None else None,
        }

    skill_tag = session.__dict__.get("skill_tag")
    skill = {"id": skill_tag.id, "name": skill_tag.name} if skill_tag is not None else None

    return {
        "id": review.id,
        "sessionId": review.session_id,
        "authorId": review.reviewer_id,
        "recipientId": review.reviewee_id,
        "skillId": session.skill_tag_id,
        "author": author,
        "skill": skill,
        "scores": {
            "knowledge": scores["knowledge"],
            "communication": scores["communication"],
            "effectiveness": scores["effectiveness"],
        },
        "comment": review.comment,
        "createdAt": review.created_at,
    }


async def create_review(
    session_id: UUID,
    data: ReviewCreateRequest,
    current_user: UserRecord,
    db: AsyncSession,
) -> dict:
    """Создаёт отзыв студента о завершённом занятии."""

    session = await review_repository.get_session(session_id, db)

    if session is None:
        raise AppError(404, "SESSION_NOT_FOUND", "Учебная сессия не найдена")

    if session.student_id != current_user.id:
        raise AppError(
            403,
            "REVIEW_ACCESS_DENIED",
            "Оставить отзыв может только студент этого занятия",
        )

    if session.status != "completed":
        raise AppError(
            422,
            "SESSION_NOT_COMPLETED",
            "Оставить отзыв можно только после завершения занятия",
        )

    existing = await review_repository.get_by_session_id(session_id, db)
    if existing is not None:
        raise AppError(
            409,
            "REVIEW_ALREADY_EXISTS",
            "Для этого занятия отзыв уже оставлен",
        )

    scores = {
        "knowledge": data.knowledgeScore,
        "communication": data.communicationScore,
        "effectiveness": data.effectivenessScore,
    }

    try:
        review = await review_repository.create(
            session_id=session_id,
            reviewer_id=current_user.id,
            reviewee_id=session.mentor_id,
            comment=data.comment,
            scores=scores,
            db=db,
        )
        await metric_service.recalculate_mentor_metrics(
            session.mentor_id,
            session.skill_tag_id,
            db,
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise AppError(
            409,
            "REVIEW_ALREADY_EXISTS",
            "Для этого занятия отзыв уже оставлен",
        ) from exc

    return _review_data(review, session)


async def get_session_review(
    session_id: UUID,
    db: AsyncSession,
) -> dict:
    """Возвращает отзыв по учебной сессии."""

    session = await review_repository.get_session(session_id, db)
    if session is None:
        raise AppError(404, "SESSION_NOT_FOUND", "Учебная сессия не найдена")

    review = await review_repository.get_by_session_id(session_id, db)
    if review is None or review.status != "published":
        raise AppError(404, "REVIEW_NOT_FOUND", "Отзыв не найден")

    return _review_data(review, session)


async def get_review(
    review_id: UUID,
    db: AsyncSession,
) -> dict:
    """Возвращает опубликованный отзыв по его идентификатору."""

    review = await review_repository.get_by_id(review_id, db)
    if review is None or review.status != "published":
        raise AppError(404, "REVIEW_NOT_FOUND", "Отзыв не найден")

    session = await review_repository.get_session(review.session_id, db)
    if session is None:
        raise AppError(404, "SESSION_NOT_FOUND", "Учебная сессия не найдена")

    return _review_data(review, session)


async def list_user_reviews(
    user_id: UUID,
    db: AsyncSession,
) -> dict:
    """Возвращает опубликованные отзывы о пользователе."""

    reviews = await review_repository.list_by_reviewee_id(user_id, db)
    items = [
        _review_data(review, review.session) for review in reviews if review.session is not None
    ]

    return {"items": items}
