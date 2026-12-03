"""Тесты API жизненного цикла учебных сессий (BACKEND-11)."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update

from app.models.category import Category
from app.models.review import Review
from app.models.session import Session as SessionModel
from app.models.skill_tag import SkillTag
from tests.conftest import AsyncSessionLocal


def _create_user(client, email: str, display_name: str) -> dict:
    """Регистрирует пользователя и возвращает его id и заголовки авторизации."""
    password = "StrongPassword123!"
    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "displayName": display_name,
            "acceptedTerms": True,
        },
    )
    assert register_resp.status_code == 201

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["accessToken"]
    return {
        "id": register_resp.json()["user"]["id"],
        "headers": {"Authorization": f"Bearer {token}"},
    }


def _create_skill(name: str = "Python") -> str:
    """Создаёт категорию и навык напрямую в тестовой БД."""

    async def _seed() -> str:
        async with AsyncSessionLocal() as db:
            category = Category(id=uuid4(), name=f"Cat-{uuid4().hex[:6]}")
            skill = SkillTag(
                id=uuid4(),
                category_id=category.id,
                name=name,
                status="active",
            )
            db.add_all([category, skill])
            await db.commit()
            return str(skill.id)

    return asyncio.run(_seed())


def _set_session_ended_at(session_id: str, ended_at: datetime) -> None:
    """Обновляет ended_at сессии в БД для проверки 72-часового окна оспаривания."""

    async def _update() -> None:
        async with AsyncSessionLocal() as db:
            await db.execute(
                update(SessionModel)
                .where(SessionModel.id == UUID(session_id))
                .values(
                    started_at=ended_at - timedelta(hours=1),
                    ended_at=ended_at,
                )
            )
            await db.commit()

    asyncio.run(_update())


def test_create_session_creates_conversation_and_optional_message(client):
    student = _create_user(client, "student1@example.com", "Student One")
    mentor = _create_user(client, "mentor1@example.com", "Mentor One")
    skill_id = _create_skill("FastAPI")

    resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": mentor["id"],
            "skillId": skill_id,
            "topic": "Разбор зависимостей FastAPI",
            "message": "Привет! Хочу разобрать Depends.",
        },
        headers=student["headers"],
    )

    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "proposed"
    assert data["mentor"]["id"] == mentor["id"]
    assert data["student"]["id"] == student["id"]
    assert data["skill"]["id"] == skill_id
    assert data["topic"] == "Разбор зависимостей FastAPI"
    assert data["conversationId"] is not None

    messages_resp = client.get(
        f"/api/v1/conversations/{data['conversationId']}/messages",
        headers=mentor["headers"],
    )
    assert messages_resp.status_code == 200
    items = messages_resp.json()["items"]
    assert len(items) == 1
    assert items[0]["text"] == "Привет! Хочу разобрать Depends."


def test_create_session_validation_and_not_found(client):
    student = _create_user(client, "student2@example.com", "Student Two")
    mentor = _create_user(client, "mentor2@example.com", "Mentor Two")
    skill_id = _create_skill("SQLAlchemy")

    self_resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": student["id"],
            "skillId": skill_id,
            "topic": "Самообучение",
        },
        headers=student["headers"],
    )
    assert self_resp.status_code == 422

    missing_mentor_resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": str(uuid4()),
            "skillId": skill_id,
            "topic": "Неизвестный ментор",
        },
        headers=student["headers"],
    )
    assert missing_mentor_resp.status_code == 404

    missing_skill_resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": mentor["id"],
            "skillId": str(uuid4()),
            "topic": "Неизвестный навык",
        },
        headers=student["headers"],
    )
    assert missing_skill_resp.status_code == 404


def test_list_and_get_sessions_with_filters_and_access(client):
    user_a = _create_user(client, "usera@example.com", "User A")
    user_b = _create_user(client, "userb@example.com", "User B")
    outsider = _create_user(client, "outsider@example.com", "Outsider")
    skill_id = _create_skill("Docker")

    create_resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": user_b["id"],
            "skillId": skill_id,
            "topic": "Docker Compose",
        },
        headers=user_a["headers"],
    )
    assert create_resp.status_code == 201
    session_id = create_resp.json()["id"]

    mentor_list = client.get(
        "/api/v1/sessions?role=mentor&status=proposed", headers=user_b["headers"]
    )
    assert mentor_list.status_code == 200
    assert mentor_list.json()["total"] == 1
    assert mentor_list.json()["limit"] == 20
    assert mentor_list.json()["offset"] == 0
    assert len(mentor_list.json()["items"]) == 1
    assert mentor_list.json()["items"][0]["id"] == session_id

    learner_list = client.get("/api/v1/sessions?role=learner", headers=user_b["headers"])
    assert learner_list.status_code == 200
    assert learner_list.json()["total"] == 0
    assert learner_list.json()["items"] == []

    detail_resp = client.get(f"/api/v1/sessions/{session_id}", headers=user_a["headers"])
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == session_id

    forbidden_resp = client.get(f"/api/v1/sessions/{session_id}", headers=outsider["headers"])
    assert forbidden_resp.status_code == 403


def test_session_lifecycle_complete_and_metrics_recalculation(client):
    student = _create_user(client, "student3@example.com", "Student Three")
    mentor = _create_user(client, "mentor3@example.com", "Mentor Three")
    initial_skill = _create_skill("Python")
    clarified_skill = _create_skill("AsyncIO")

    create_resp = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": mentor["id"],
            "skillId": initial_skill,
            "topic": "Асинхронность",
        },
        headers=student["headers"],
    )
    assert create_resp.status_code == 201
    session_id = create_resp.json()["id"]

    # Ученик не может принять собственное предложение
    assert (
        client.post(f"/api/v1/sessions/{session_id}/accept", headers=student["headers"]).status_code
        == 403
    )

    accept_resp = client.post(f"/api/v1/sessions/{session_id}/accept", headers=mentor["headers"])
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "agreed"

    start_resp = client.post(f"/api/v1/sessions/{session_id}/start", headers=student["headers"])
    assert start_resp.status_code == 200
    assert start_resp.json()["status"] == "in_progress"
    assert start_resp.json()["startTime"] is not None

    # Ученик не может изменить skillId при завершении
    assert (
        client.post(
            f"/api/v1/sessions/{session_id}/complete",
            json={"skillId": clarified_skill},
            headers=student["headers"],
        ).status_code
        == 403
    )

    complete_resp = client.post(
        f"/api/v1/sessions/{session_id}/complete",
        json={"skillId": clarified_skill},
        headers=mentor["headers"],
    )
    assert complete_resp.status_code == 200
    completed = complete_resp.json()
    assert completed["status"] == "completed"
    assert completed["skill"]["id"] == clarified_skill
    assert completed["endTime"] is not None
    assert completed["disputeDeadline"] is not None

    metrics_resp = client.get(f"/api/v1/users/{mentor['id']}/metrics")
    assert metrics_resp.status_code == 200
    metrics = metrics_resp.json()
    assert metrics["completedSessionsCount"] == 1
    assert len(metrics["hardSkills"]) == 1
    assert metrics["hardSkills"][0]["skillId"] == clarified_skill
    assert metrics["hardSkills"][0]["completedSessionsCount"] == 1
    assert metrics["hardSkills"][0]["uniqueLearnersCount"] == 1


def test_session_reject_cancel_and_invalid_transitions(client):
    student = _create_user(client, "student4@example.com", "Student Four")
    mentor = _create_user(client, "mentor4@example.com", "Mentor Four")
    skill_id = _create_skill("PostgreSQL")

    first = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Индексы"},
        headers=student["headers"],
    ).json()

    # Нельзя начать непринятую сессию
    assert (
        client.post(f"/api/v1/sessions/{first['id']}/start", headers=mentor["headers"]).status_code
        == 409
    )

    reject_resp = client.post(f"/api/v1/sessions/{first['id']}/reject", headers=mentor["headers"])
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    # Нельзя отменить уже отклонённую сессию
    assert (
        client.post(
            f"/api/v1/sessions/{first['id']}/cancel", headers=student["headers"]
        ).status_code
        == 409
    )

    second = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Транзакции"},
        headers=student["headers"],
    ).json()

    cancel_resp = client.post(f"/api/v1/sessions/{second['id']}/cancel", headers=student["headers"])
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"


def test_dispute_session_within_and_after_72h(client):
    student = _create_user(client, "student5@example.com", "Student Five")
    mentor = _create_user(client, "mentor5@example.com", "Mentor Five")
    skill_id = _create_skill("Testing")

    session_a = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Pytest"},
        headers=student["headers"],
    ).json()
    client.post(f"/api/v1/sessions/{session_a['id']}/accept", headers=mentor["headers"])
    client.post(f"/api/v1/sessions/{session_a['id']}/start", headers=student["headers"])
    client.post(f"/api/v1/sessions/{session_a['id']}/complete", headers=mentor["headers"])

    dispute_resp = client.post(
        f"/api/v1/sessions/{session_a['id']}/dispute",
        json={"reason": "Занятие не состоялось"},
        headers=student["headers"],
    )
    assert dispute_resp.status_code == 200
    disputed = dispute_resp.json()
    assert disputed["status"] == "under_review"
    assert disputed["disputeReason"] == "Занятие не состоялось"
    assert disputed["disputedAt"] is not None

    # После оспаривания сессия исключается из расчёта метрик
    metrics_resp = client.get(f"/api/v1/users/{mentor['id']}/metrics")
    assert metrics_resp.status_code == 200
    assert metrics_resp.json()["completedSessionsCount"] == 0

    # Проверка истечения 72-часового окна
    session_b = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Mocking"},
        headers=student["headers"],
    ).json()
    client.post(f"/api/v1/sessions/{session_b['id']}/accept", headers=mentor["headers"])
    client.post(f"/api/v1/sessions/{session_b['id']}/start", headers=student["headers"])
    client.post(f"/api/v1/sessions/{session_b['id']}/complete", headers=mentor["headers"])

    _set_session_ended_at(session_b["id"], datetime.now(UTC) - timedelta(hours=73))

    expired_resp = client.post(
        f"/api/v1/sessions/{session_b['id']}/dispute",
        json={"reason": "Слишком поздно"},
        headers=student["headers"],
    )
    assert expired_resp.status_code == 409


def test_create_session_with_blank_message_and_pagination(client):
    student = _create_user(client, "student6@example.com", "Student Six")
    mentor = _create_user(client, "mentor6@example.com", "Mentor Six")
    skill_id = _create_skill("Redis")

    first = client.post(
        "/api/v1/sessions",
        json={
            "mentorId": mentor["id"],
            "skillId": skill_id,
            "topic": "Кэширование",
            "message": "   ",
        },
        headers=student["headers"],
    )
    assert first.status_code == 201
    conv_id = first.json()["conversationId"]
    assert conv_id is not None

    messages_resp = client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=mentor["headers"],
    )
    assert messages_resp.status_code == 200
    assert messages_resp.json()["items"] == []

    second = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Очереди"},
        headers=student["headers"],
    )
    assert second.status_code == 201

    page_1 = client.get("/api/v1/sessions?limit=1&offset=0", headers=student["headers"])
    assert page_1.status_code == 200
    assert page_1.json()["total"] == 2
    assert page_1.json()["limit"] == 1
    assert page_1.json()["offset"] == 0
    assert len(page_1.json()["items"]) == 1

    page_2 = client.get("/api/v1/sessions?limit=1&offset=1", headers=student["headers"])
    assert page_2.status_code == 200
    assert page_2.json()["total"] == 2
    assert len(page_2.json()["items"]) == 1
    assert page_1.json()["items"][0]["id"] != page_2.json()["items"][0]["id"]

    next_cursor = page_1.json()["page"]["nextCursor"]
    assert next_cursor is not None
    cursor_page = client.get(
        f"/api/v1/sessions?limit=1&cursor={next_cursor}",
        headers=student["headers"],
    )
    assert cursor_page.status_code == 200
    assert cursor_page.json()["items"][0]["id"] == page_2.json()["items"][0]["id"]
    assert cursor_page.json()["page"]["nextCursor"] is None
    assert (
        client.get(f"/api/v1/sessions?cursor={uuid4()}", headers=student["headers"]).status_code
        == 400
    )


def test_student_complete_cancel_states_and_dispute_updates_review(client):
    student = _create_user(client, "student7@example.com", "Student Seven")
    mentor = _create_user(client, "mentor7@example.com", "Mentor Seven")
    skill_id = _create_skill("Kubernetes")

    # Отмена из статуса agreed и in_progress
    s_agreed = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Pods"},
        headers=student["headers"],
    ).json()
    accept_agreed = client.post(
        f"/api/v1/sessions/{s_agreed['id']}/accept", headers=mentor["headers"]
    )
    assert accept_agreed.status_code == 200
    cancel_agreed = client.post(
        f"/api/v1/sessions/{s_agreed['id']}/cancel", headers=mentor["headers"]
    )
    assert cancel_agreed.status_code == 200
    assert cancel_agreed.json()["status"] == "cancelled"

    s_in_progress = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Ingress"},
        headers=student["headers"],
    ).json()
    client.post(f"/api/v1/sessions/{s_in_progress['id']}/accept", headers=mentor["headers"])
    client.post(f"/api/v1/sessions/{s_in_progress['id']}/start", headers=student["headers"])
    cancel_in_progress = client.post(
        f"/api/v1/sessions/{s_in_progress['id']}/cancel", headers=student["headers"]
    )
    assert cancel_in_progress.status_code == 200
    assert cancel_in_progress.json()["status"] == "cancelled"

    # Завершение сессии учеником без тела запроса + перевод отзыва в under_review при споре
    s_complete = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Helm"},
        headers=student["headers"],
    ).json()
    client.post(f"/api/v1/sessions/{s_complete['id']}/accept", headers=mentor["headers"])
    client.post(f"/api/v1/sessions/{s_complete['id']}/start", headers=mentor["headers"])
    complete_resp = client.post(
        f"/api/v1/sessions/{s_complete['id']}/complete", headers=student["headers"]
    )
    assert complete_resp.status_code == 200
    assert complete_resp.json()["status"] == "completed"

    # Запрещено отменять завершённую сессию
    assert (
        client.post(
            f"/api/v1/sessions/{s_complete['id']}/cancel", headers=student["headers"]
        ).status_code
        == 409
    )

    async def _create_and_fetch_review() -> UUID:
        async with AsyncSessionLocal() as db:
            review = Review(
                id=uuid4(),
                session_id=UUID(s_complete["id"]),
                reviewer_id=UUID(student["id"]),
                reviewee_id=UUID(mentor["id"]),
                comment="Отлично",
                status="published",
            )
            db.add(review)
            await db.commit()
            return review.id

    review_id = asyncio.run(_create_and_fetch_review())

    dispute_resp = client.post(
        f"/api/v1/sessions/{s_complete['id']}/dispute",
        json={"reason": "Проверка отзыва при споре"},
        headers=mentor["headers"],
    )
    assert dispute_resp.status_code == 200
    assert dispute_resp.json()["status"] == "under_review"

    async def _get_review_status() -> str:
        async with AsyncSessionLocal() as db:
            res = await db.scalar(select(Review.status).where(Review.id == review_id))
            assert res is not None
            return res

    assert asyncio.run(_get_review_status()) == "under_review"


def test_self_dispute_is_forbidden(client):
    student = _create_user(client, "student8@example.com", "Student Eight")
    mentor = _create_user(client, "mentor8@example.com", "Mentor Eight")
    skill_id = _create_skill("GraphQL")

    session = client.post(
        "/api/v1/sessions",
        json={"mentorId": mentor["id"], "skillId": skill_id, "topic": "Schemas"},
        headers=student["headers"],
    ).json()
    client.post(f"/api/v1/sessions/{session['id']}/accept", headers=mentor["headers"])
    client.post(f"/api/v1/sessions/{session['id']}/start", headers=student["headers"])
    client.post(f"/api/v1/sessions/{session['id']}/complete", headers=mentor["headers"])

    self_dispute = client.post(
        f"/api/v1/sessions/{session['id']}/dispute",
        json={"reason": "Сам завершил и сам оспариваю"},
        headers=mentor["headers"],
    )
    assert self_dispute.status_code == 403
    assert self_dispute.json()["error"]["code"] == "SELF_DISPUTE_FORBIDDEN"
