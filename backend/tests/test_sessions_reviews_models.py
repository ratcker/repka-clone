"""Проверки ограничений базы данных для учебных сессий и отзывов."""

import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.models import Category, Review, ReviewScore, Session, SkillTag, User


async def _create_test_data():
    """Создаёт участников, навык, сессию и отзыв в тестовой БД."""
    mentor_id = uuid4()
    student_id = uuid4()
    category_id = uuid4()
    skill_id = uuid4()
    session_id = uuid4()
    review_id = uuid4()

    async with AsyncSessionLocal() as db:
        async with db.begin():
            await db.execute(
                insert(User),
                [
                    {
                        "id": mentor_id,
                        "email": f"{mentor_id}@example.com",
                        "password_hash": "test-hash",
                    },
                    {
                        "id": student_id,
                        "email": f"{student_id}@example.com",
                        "password_hash": "test-hash",
                    },
                ],
            )

            await db.execute(
                insert(Category).values(
                    id=category_id,
                    name=f"Test-{category_id}",
                )
            )

            await db.execute(
                insert(SkillTag).values(
                    id=skill_id,
                    category_id=category_id,
                    name=f"Skill-{skill_id}",
                )
            )

            await db.execute(
                insert(Session).values(
                    id=session_id,
                    mentor_id=mentor_id,
                    student_id=student_id,
                    skill_tag_id=skill_id,
                    topic="Тестовая учебная сессия",
                )
            )

            await db.execute(
                insert(Review).values(
                    id=review_id,
                    session_id=session_id,
                    reviewer_id=student_id,
                    reviewee_id=mentor_id,
                    comment="Тестовый отзыв",
                )
            )

    return {
        "mentor_id": mentor_id,
        "student_id": student_id,
        "skill_id": skill_id,
        "session_id": session_id,
        "review_id": review_id,
    }


async def _expect_integrity_error(statement):
    """Проверяет, что PostgreSQL отклоняет запрещённую запись."""
    async with AsyncSessionLocal() as db:
        with pytest.raises(IntegrityError):
            async with db.begin():
                await db.execute(statement)


def test_session_different_users(test_database):
    """Наставник и студент не могут быть одним пользователем."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(Session).values(
                id=uuid4(),
                mentor_id=data["mentor_id"],
                student_id=data["mentor_id"],
                skill_tag_id=data["skill_id"],
                topic="Недопустимая сессия",
            )
        )

    asyncio.run(check())


def test_one_review_per_session(test_database):
    """На одну сессию нельзя создать два отзыва."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(Review).values(
                id=uuid4(),
                session_id=data["session_id"],
                reviewer_id=data["mentor_id"],
                reviewee_id=data["student_id"],
            )
        )

    asyncio.run(check())


@pytest.mark.parametrize("value", [0, 6])
def test_score_range(test_database, value):
    """Оценка должна находиться в диапазоне 1–5."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(ReviewScore).values(
                id=uuid4(),
                review_id=data["review_id"],
                criterion_code="knowledge",
                value=value,
            )
        )

    asyncio.run(check())


def test_unique_review_criterion(test_database):
    """Один критерий нельзя оценить дважды в одном отзыве."""

    async def check():
        data = await _create_test_data()

        async with AsyncSessionLocal() as db:
            async with db.begin():
                await db.execute(
                    insert(ReviewScore).values(
                        id=uuid4(),
                        review_id=data["review_id"],
                        criterion_code="communication",
                        value=5,
                    )
                )

        await _expect_integrity_error(
            insert(ReviewScore).values(
                id=uuid4(),
                review_id=data["review_id"],
                criterion_code="communication",
                value=4,
            )
        )

    asyncio.run(check())


def test_session_invalid_status(test_database):
    """Статус сессии должен входить в допустимый список."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(Session).values(
                id=uuid4(),
                mentor_id=data["mentor_id"],
                student_id=data["student_id"],
                skill_tag_id=data["skill_id"],
                topic="Сессия с неверным статусом",
                status="unknown_status",
            )
        )

    asyncio.run(check())


def test_session_blank_topic(test_database):
    """Тема сессии не может быть пустой или состоять только из пробелов."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(Session).values(
                id=uuid4(),
                mentor_id=data["mentor_id"],
                student_id=data["student_id"],
                skill_tag_id=data["skill_id"],
                topic="   ",
            )
        )

    asyncio.run(check())


def test_review_different_users(test_database):
    """Автор отзыва и получатель отзыва не могут совпадать."""

    async def check():
        data = await _create_test_data()
        extra_session_id = uuid4()

        async with AsyncSessionLocal() as db:
            async with db.begin():
                await db.execute(
                    insert(Session).values(
                        id=extra_session_id,
                        mentor_id=data["mentor_id"],
                        student_id=data["student_id"],
                        skill_tag_id=data["skill_id"],
                        topic="Вторая сессия",
                    )
                )

        await _expect_integrity_error(
            insert(Review).values(
                id=uuid4(),
                session_id=extra_session_id,
                reviewer_id=data["student_id"],
                reviewee_id=data["student_id"],
            )
        )

    asyncio.run(check())


def test_review_invalid_status(test_database):
    """Статус отзыва должен входить в допустимый список."""

    async def check():
        data = await _create_test_data()
        extra_session_id = uuid4()

        async with AsyncSessionLocal() as db:
            async with db.begin():
                await db.execute(
                    insert(Session).values(
                        id=extra_session_id,
                        mentor_id=data["mentor_id"],
                        student_id=data["student_id"],
                        skill_tag_id=data["skill_id"],
                        topic="Сессия для проверки статуса отзыва",
                    )
                )

        await _expect_integrity_error(
            insert(Review).values(
                id=uuid4(),
                session_id=extra_session_id,
                reviewer_id=data["student_id"],
                reviewee_id=data["mentor_id"],
                status="invalid_status",
            )
        )

    asyncio.run(check())


def test_score_invalid_criterion(test_database):
    """Код критерия оценки должен входить в допустимый список."""

    async def check():
        data = await _create_test_data()

        await _expect_integrity_error(
            insert(ReviewScore).values(
                id=uuid4(),
                review_id=data["review_id"],
                criterion_code="unknown_criterion",
                value=5,
            )
        )

    asyncio.run(check())


def test_valid_session_review_and_boundary_scores(test_database):
    """Успешное сохранение сессии, отзыва, граничных оценок 1 и 5 и связей ORM."""

    async def check():
        data = await _create_test_data()

        async with AsyncSessionLocal() as db:
            async with db.begin():
                await db.execute(
                    insert(ReviewScore),
                    [
                        {
                            "id": uuid4(),
                            "review_id": data["review_id"],
                            "criterion_code": "knowledge",
                            "value": 1,
                        },
                        {
                            "id": uuid4(),
                            "review_id": data["review_id"],
                            "criterion_code": "communication",
                            "value": 5,
                        },
                        {
                            "id": uuid4(),
                            "review_id": data["review_id"],
                            "criterion_code": "effectiveness",
                            "value": 3,
                        },
                    ],
                )

            session = await db.scalar(
                select(Session)
                .where(Session.id == data["session_id"])
                .options(selectinload(Session.review).selectinload(Review.scores))
            )

            assert session is not None
            assert session.status == "proposed"
            assert session.review is not None
            assert session.review.status == "published"
            assert {s.criterion_code: s.value for s in session.review.scores} == {
                "knowledge": 1,
                "communication": 5,
                "effectiveness": 3,
            }

    asyncio.run(check())
