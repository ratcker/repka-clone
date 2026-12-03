"""Бизнес-логика и state machine жизненного цикла учебных сессий."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models.session import Session
from app.models.user import User
from app.repositories.catalog_repository import catalog_repository
from app.repositories.conversation_repository import conversation_repository
from app.repositories.session_repository import session_repository
from app.repositories.user_repository import UserRecord
from app.schemas.session import (
    SessionCompleteRequest,
    SessionCreate,
    SessionDisputeRequest,
    SessionListResponse,
    SessionPageResponse,
    SessionParticipantResponse,
    SessionResponse,
    SessionRoleFilter,
    SessionSkillResponse,
    SessionStatus,
)
from app.services import metric_service

_CANCELLABLE_STATUSES = frozenset({"proposed", "agreed", "in_progress"})


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _format_participant(user: User) -> SessionParticipantResponse:
    display_name = (
        user.profile.display_name
        if user.profile is not None and user.profile.display_name
        else "Пользователь"
    )
    avatar_url = user.profile.avatar_url if user.profile is not None else None
    return SessionParticipantResponse(
        id=user.id,
        displayName=display_name,
        avatarUrl=avatar_url,
    )


def _format_session(session_obj: Session) -> SessionResponse:
    dispute_deadline = (
        _ensure_utc(session_obj.ended_at) + timedelta(hours=settings.SESSION_DISPUTE_WINDOW_HOURS)
        if session_obj.ended_at is not None
        else None
    )
    return SessionResponse(
        id=session_obj.id,
        mentor=_format_participant(session_obj.mentor),
        student=_format_participant(session_obj.student),
        skill=SessionSkillResponse(
            id=session_obj.skill_tag.id,
            name=session_obj.skill_tag.name,
        ),
        conversationId=session_obj.conversation_id,
        topic=session_obj.topic,
        status=session_obj.status,  # type: ignore[arg-type]
        startTime=session_obj.started_at,
        endTime=session_obj.ended_at,
        disputeDeadline=dispute_deadline,
        disputeReason=session_obj.dispute_reason,
        disputedAt=session_obj.disputed_at,
        hasReview=session_obj.review is not None,
        createdAt=session_obj.created_at,
    )


async def _get_participant_session(
    session_id: UUID,
    user_id: UUID,
    db: AsyncSession,
    *,
    for_update: bool = False,
) -> Session:
    session_obj = await session_repository.get_by_id(
        session_id,
        db,
        for_update=for_update,
    )
    if session_obj is None:
        raise AppError(404, "SESSION_NOT_FOUND", "Учебная сессия не найдена")
    if user_id not in (session_obj.mentor_id, session_obj.student_id):
        raise AppError(403, "SESSION_ACCESS_DENIED", "Нет доступа к этой учебной сессии")
    return session_obj


async def create_session(
    current_user: UserRecord,
    data: SessionCreate,
    db: AsyncSession,
) -> SessionResponse:
    """Создаёт предложение учебного занятия и связывает его с диалогом."""
    if data.mentorId == current_user.id:
        raise AppError(
            422,
            "SELF_SESSION_FORBIDDEN",
            "Нельзя предложить учебное занятие самому себе",
        )

    mentor = await conversation_repository.get_active_user(data.mentorId, db)
    if mentor is None:
        raise AppError(404, "USER_NOT_FOUND", "Ментор не найден")

    skill = await catalog_repository.get_skill_by_id(data.skillId, session=db)
    if skill is None or skill.status != "active":
        raise AppError(404, "SKILL_NOT_FOUND", "Навык не найден")

    conversation = await conversation_repository.get_or_create_conversation(
        current_user.id,
        data.mentorId,
        db,
    )
    if data.message:
        await conversation_repository.create_message(
            conversation.id,
            current_user.id,
            data.message,
            db,
        )

    session_obj = await session_repository.create_session(
        mentor_id=data.mentorId,
        student_id=current_user.id,
        skill_tag_id=data.skillId,
        conversation_id=conversation.id,
        topic=data.topic,
        db=db,
    )
    await db.commit()
    return _format_session(session_obj)


async def list_sessions(
    current_user: UserRecord,
    role: SessionRoleFilter | None,
    status: SessionStatus | None,
    limit: int,
    offset: int,
    db: AsyncSession,
    cursor: UUID | None = None,
) -> SessionListResponse:
    """Возвращает список учебных сессий текущего пользователя."""
    try:
        sessions, total, next_cursor = await session_repository.list_user_sessions(
            user_id=current_user.id,
            role=role,
            status=status,
            limit=limit,
            offset=offset,
            cursor=cursor,
            db=db,
        )
    except ValueError as exc:
        raise AppError(400, "INVALID_CURSOR", "Передан некорректный курсор") from exc
    return SessionListResponse(
        items=[_format_session(item) for item in sessions],
        page=SessionPageResponse(limit=limit, nextCursor=next_cursor),
        total=total,
        limit=limit,
        offset=offset,
    )


async def get_session(
    session_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> SessionResponse:
    """Возвращает детальную информацию об учебной сессии для её участника."""
    session_obj = await _get_participant_session(session_id, current_user.id, db)
    return _format_session(session_obj)


async def accept_session(
    session_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> SessionResponse:
    """Принятие предложения занятия ментором (proposed -> agreed)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if current_user.id != session_obj.mentor_id:
        raise AppError(
            403,
            "SESSION_ACTION_FORBIDDEN",
            "Принять предложение о занятии может только ментор",
        )
    if session_obj.status != "proposed":
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Принять можно только занятие в статусе proposed",
        )

    session_obj.status = "agreed"
    await db.commit()
    return _format_session(session_obj)


async def reject_session(
    session_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> SessionResponse:
    """Отклонение предложения занятия ментором (proposed -> rejected)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if current_user.id != session_obj.mentor_id:
        raise AppError(
            403,
            "SESSION_ACTION_FORBIDDEN",
            "Отклонить предложение о занятии может только ментор",
        )
    if session_obj.status != "proposed":
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Отклонить можно только занятие в статусе proposed",
        )

    session_obj.status = "rejected"
    await db.commit()
    return _format_session(session_obj)


async def cancel_session(
    session_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> SessionResponse:
    """Отмена занятия любым участником (proposed | agreed | in_progress -> cancelled)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if session_obj.status not in _CANCELLABLE_STATUSES:
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Отменить можно только незавершённое занятие",
        )

    session_obj.status = "cancelled"
    await db.commit()
    return _format_session(session_obj)


async def start_session(
    session_id: UUID,
    current_user: UserRecord,
    db: AsyncSession,
) -> SessionResponse:
    """Начало занятия любым участником (agreed -> in_progress)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if session_obj.status != "agreed":
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Начать можно только согласованное занятие",
        )

    session_obj.status = "in_progress"
    session_obj.started_at = datetime.now(UTC)
    await db.commit()
    return _format_session(session_obj)


async def complete_session(
    session_id: UUID,
    current_user: UserRecord,
    data: SessionCompleteRequest | None,
    db: AsyncSession,
) -> SessionResponse:
    """Завершение занятия любым участником (in_progress -> completed)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if session_obj.status != "in_progress":
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Завершить можно только занятие в статусе in_progress",
        )

    skill_changed = False
    if data is not None and data.skillId is not None and data.skillId != session_obj.skill_tag_id:
        if current_user.id != session_obj.mentor_id:
            raise AppError(
                403,
                "SKILL_CHANGE_FORBIDDEN",
                "Уточнить навык при завершении занятия может только ментор",
            )
        skill = await catalog_repository.get_skill_by_id(data.skillId, session=db)
        if skill is None or skill.status != "active":
            raise AppError(404, "SKILL_NOT_FOUND", "Навык не найден")
        session_obj.skill_tag_id = data.skillId
        skill_changed = True

    session_obj.status = "completed"
    session_obj.ended_at = datetime.now(UTC)
    session_obj.completed_by_id = current_user.id
    if skill_changed:
        session_obj = await session_repository.reload_session(session_obj, db)
    else:
        await db.flush()

    await metric_service.recalculate_mentor_metrics(
        session_obj.mentor_id,
        session_obj.skill_tag_id,
        db,
    )
    await db.commit()
    return _format_session(session_obj)


async def dispute_session(
    session_id: UUID,
    current_user: UserRecord,
    data: SessionDisputeRequest,
    db: AsyncSession,
) -> SessionResponse:
    """Оспаривание завершения занятия в течение 72 часов (completed -> under_review)."""
    session_obj = await _get_participant_session(
        session_id,
        current_user.id,
        db,
        for_update=True,
    )
    if session_obj.status != "completed":
        raise AppError(
            409,
            "INVALID_STATE_TRANSITION",
            "Оспорить можно только завершённое занятие",
        )

    if session_obj.completed_by_id == current_user.id:
        raise AppError(
            403,
            "SELF_DISPUTE_FORBIDDEN",
            "Оспорить завершение может только второй участник занятия",
        )

    if session_obj.ended_at is None:
        raise AppError(
            409,
            "DISPUTE_WINDOW_EXPIRED",
            "Время завершения занятия не зафиксировано",
        )

    deadline = _ensure_utc(session_obj.ended_at) + timedelta(
        hours=settings.SESSION_DISPUTE_WINDOW_HOURS
    )
    if datetime.now(UTC) > deadline:
        raise AppError(
            409,
            "DISPUTE_WINDOW_EXPIRED",
            "Срок оспаривания завершения занятия (72 часа) истёк",
        )

    session_obj.status = "under_review"
    session_obj.dispute_reason = data.reason
    session_obj.disputed_at = datetime.now(UTC)
    if session_obj.review is not None:
        session_obj.review.status = "under_review"

    await db.flush()
    await metric_service.recalculate_mentor_metrics(
        session_obj.mentor_id,
        session_obj.skill_tag_id,
        db,
    )
    await db.commit()
    return _format_session(session_obj)
