"""Интеграционные тесты API отзывов."""

import asyncio
from uuid import uuid4

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.category import Category
from app.models.session import Session
from app.models.skill_tag import SkillTag
from app.repositories.user_repository import user_repository


def _create_review_scenario(status="completed"):
    """Создаёт наставника, студента, постороннего пользователя и сессию."""

    async def seed():
        suffix = uuid4().hex

        async with AsyncSessionLocal() as db:
            mentor = await user_repository.create(
                f"mentor-{suffix}@example.com",
                "unused",
                "Наставник",
                session=db,
            )
            student = await user_repository.create(
                f"student-{suffix}@example.com",
                "unused",
                "Студент",
                session=db,
            )
            outsider = await user_repository.create(
                f"outsider-{suffix}@example.com",
                "unused",
                "Посторонний",
                session=db,
            )

            category = Category(id=uuid4(), name=f"Category-{suffix}")
            skill = SkillTag(
                id=uuid4(),
                category_id=category.id,
                name=f"Skill-{suffix}",
            )
            session = Session(
                id=uuid4(),
                mentor_id=mentor.id,
                student_id=student.id,
                skill_tag_id=skill.id,
                topic="Тестовая учебная сессия",
                status=status,
            )

            db.add_all([category, skill, session])
            await db.commit()

        return {
            "mentor": mentor,
            "student": student,
            "outsider": outsider,
            "session": session,
            "student_headers": {"Authorization": f"Bearer {create_access_token(student.id)}"},
            "outsider_headers": {"Authorization": f"Bearer {create_access_token(outsider.id)}"},
        }

    return asyncio.run(seed())


def test_create_and_get_review(client):
    """Студент создаёт отзыв, который доступен через GET-маршруты."""
    data = _create_review_scenario()

    payload = {
        "knowledgeScore": 5,
        "communicationScore": 4,
        "effectivenessScore": 5,
        "comment": "Понятно объяснил материал.",
    }

    response = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json=payload,
        headers=data["student_headers"],
    )

    assert response.status_code == 201
    review = response.json()
    assert review["sessionId"] == str(data["session"].id)
    assert review["authorId"] == str(data["student"].id)
    assert review["recipientId"] == str(data["mentor"].id)
    assert review["skillId"] == str(data["session"].skill_tag_id)
    assert review["scores"] == {
        "knowledge": 5,
        "communication": 4,
        "effectiveness": 5,
    }
    assert review["comment"] == payload["comment"]

    by_session = client.get(f"/api/v1/sessions/{data['session'].id}/review")
    assert by_session.status_code == 200
    assert by_session.json()["id"] == review["id"]

    by_id = client.get(f"/api/v1/reviews/{review['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["id"] == review["id"]

    user_reviews = client.get(f"/api/v1/users/{data['mentor'].id}/reviews")
    assert user_reviews.status_code == 200
    assert len(user_reviews.json()["items"]) == 1
    assert user_reviews.json()["items"][0]["id"] == review["id"]


def test_duplicate_review_returns_conflict(client):
    """Для одной сессии нельзя создать два отзыва."""
    data = _create_review_scenario()
    payload = {
        "knowledgeScore": 5,
        "communicationScore": 5,
        "effectivenessScore": 5,
    }
    url = f"/api/v1/sessions/{data['session'].id}/review"

    first = client.post(
        url,
        json=payload,
        headers=data["student_headers"],
    )
    second = client.post(
        url,
        json=payload,
        headers=data["student_headers"],
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "REVIEW_ALREADY_EXISTS"


def test_only_session_student_can_create_review(client):
    """Посторонний пользователь не может оставить отзыв."""
    data = _create_review_scenario()

    response = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json={
            "knowledgeScore": 5,
            "communicationScore": 5,
            "effectivenessScore": 5,
        },
        headers=data["outsider_headers"],
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "REVIEW_ACCESS_DENIED"


def test_review_requires_completed_session(client):
    """Отзыв нельзя оставить до завершения сессии."""
    data = _create_review_scenario(status="in_progress")

    response = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json={
            "knowledgeScore": 5,
            "communicationScore": 5,
            "effectivenessScore": 5,
        },
        headers=data["student_headers"],
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "SESSION_NOT_COMPLETED"


def test_review_score_validation(client):
    """Оценка должна находиться в диапазоне от 1 до 5."""
    data = _create_review_scenario()

    response = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json={
            "knowledgeScore": 6,
            "communicationScore": 5,
            "effectivenessScore": 5,
        },
        headers=data["student_headers"],
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_review_requires_authentication(client):
    """Без токена авторизации создать отзыв нельзя."""
    data = _create_review_scenario()

    response = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json={
            "knowledgeScore": 5,
            "communicationScore": 5,
            "effectivenessScore": 5,
        },
    )

    assert response.status_code == 401


def test_list_user_reviews(client):
    """Возвращает опубликованные отзывы о менторе."""
    data = _create_review_scenario()
    create_resp = client.post(
        f"/api/v1/sessions/{data['session'].id}/review",
        json={
            "knowledgeScore": 5,
            "communicationScore": 4,
            "effectivenessScore": 5,
            "comment": "Отлично!",
        },
        headers=data["student_headers"],
    )
    assert create_resp.status_code == 201

    list_resp = client.get(f"/api/v1/users/{data['mentor'].id}/reviews")
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert len(items) == 1
    assert items[0]["sessionId"] == str(data["session"].id)
    assert items[0]["comment"] == "Отлично!"
