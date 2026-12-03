import asyncio
from uuid import uuid4

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.category import Category
from app.models.review import Review
from app.models.review_score import ReviewScore
from app.models.session import Session
from app.models.skill_tag import SkillTag
from app.repositories.user_repository import user_repository
from app.services import metric_service


def test_reactions_and_karma_idempotency(client):
    async def seed():
        category = Category(id=uuid4(), name="Python")
        async with AsyncSessionLocal() as session:
            post_author = await user_repository.create(
                "post_author@example.com", "unused", "Автор поста", session=session
            )
            comment_author = await user_repository.create(
                "comment_author@example.com", "unused", "Автор комментария", session=session
            )
            reactor = await user_repository.create(
                "reactor@example.com", "unused", "Читатель", session=session
            )
            session.add(category)
            await session.commit()
        return post_author, comment_author, reactor, category

    post_author, comment_author, reactor, category = asyncio.run(seed())
    post_author_headers = {"Authorization": f"Bearer {create_access_token(post_author.id)}"}
    comment_author_headers = {"Authorization": f"Bearer {create_access_token(comment_author.id)}"}
    reactor_headers = {"Authorization": f"Bearer {create_access_token(reactor.id)}"}

    post_resp = client.post(
        "/api/v1/posts",
        headers=post_author_headers,
        json={"categoryId": str(category.id), "title": "Вопрос", "content": "Текст вопроса"},
    )
    assert post_resp.status_code == 201
    post_id = post_resp.json()["id"]

    post_author_metrics = client.get(f"/api/v1/users/{post_author.id}/metrics")
    assert post_author_metrics.status_code == 200
    assert post_author_metrics.json()["karma"] == settings.KARMA_POST_CREATED

    # Комментарий под собственным постом не должен начислять Karma автору поста
    self_comment_resp = client.post(
        f"/api/v1/posts/{post_id}/comments",
        headers=post_author_headers,
        json={"content": "Уточнение к вопросу"},
    )
    assert self_comment_resp.status_code == 201
    assert (
        client.get(f"/api/v1/users/{post_author.id}/metrics").json()["karma"]
        == settings.KARMA_POST_CREATED
    )

    comment_resp = client.post(
        f"/api/v1/posts/{post_id}/comments",
        headers=comment_author_headers,
        json={"content": "Полезный ответ"},
    )
    assert comment_resp.status_code == 201
    comment_id = comment_resp.json()["id"]

    # Нельзя ставить реакцию на собственный комментарий
    self_reaction = client.post(
        f"/api/v1/comments/{comment_id}/reactions",
        headers=comment_author_headers,
    )
    assert self_reaction.status_code == 403

    # Первая реакция начисляет Karma автору комментария
    add_resp = client.post(
        f"/api/v1/comments/{comment_id}/reactions",
        headers=reactor_headers,
    )
    assert add_resp.status_code == 201
    assert add_resp.json()["commentId"] == comment_id
    assert add_resp.json()["userId"] == str(reactor.id)

    expected_karma = settings.KARMA_COMMENT_CREATED + settings.KARMA_COMMENT_REACTION_RECEIVED
    metrics_after_add = client.get(f"/api/v1/users/{comment_author.id}/metrics").json()
    assert metrics_after_add["karma"] == expected_karma

    comments_list = client.get(f"/api/v1/posts/{post_id}/comments").json()["items"]
    target_comment = next(c for c in comments_list if c["id"] == comment_id)
    assert target_comment["reactionsCount"] == 1

    # Повторный POST идемпотентен и не начисляет Karma повторно
    duplicate_resp = client.post(
        f"/api/v1/comments/{comment_id}/reactions",
        headers=reactor_headers,
    )
    assert duplicate_resp.status_code == 201
    assert (
        client.get(f"/api/v1/users/{comment_author.id}/metrics").json()["karma"] == expected_karma
    )

    # Снятие реакции обнуляет счётчик, но не списывает Karma
    del_resp = client.delete(
        f"/api/v1/comments/{comment_id}/reactions",
        headers=reactor_headers,
    )
    assert del_resp.status_code == 204
    items_after_del = client.get(f"/api/v1/posts/{post_id}/comments").json()["items"]
    assert next(c for c in items_after_del if c["id"] == comment_id)["reactionsCount"] == 0
    assert (
        client.get(f"/api/v1/users/{comment_author.id}/metrics").json()["karma"] == expected_karma
    )

    # Повторная постановка реакции после снятия не начисляет Karma повторно
    readd_resp = client.post(
        f"/api/v1/comments/{comment_id}/reactions",
        headers=reactor_headers,
    )
    assert readd_resp.status_code == 201
    items_after_readd = client.get(f"/api/v1/posts/{post_id}/comments").json()["items"]
    assert next(c for c in items_after_readd if c["id"] == comment_id)["reactionsCount"] == 1
    assert (
        client.get(f"/api/v1/users/{comment_author.id}/metrics").json()["karma"] == expected_karma
    )


def test_hard_and_soft_skills_calculation_and_under_review_exclusion(client):
    async def seed():
        category = Category(id=uuid4(), name="Backend")
        skill = SkillTag(id=uuid4(), category_id=category.id, name="FastAPI")
        async with AsyncSessionLocal() as db:
            mentor = await user_repository.create(
                "mentor@example.com", "unused", "Ментор", session=db
            )
            student1 = await user_repository.create(
                "student1@example.com", "unused", "Ученик 1", session=db
            )
            student2 = await user_repository.create(
                "student2@example.com", "unused", "Ученик 2", session=db
            )
            db.add_all([category, skill])
            await db.commit()
        return mentor, student1, student2, skill

    mentor, student1, student2, skill = asyncio.run(seed())

    # До появления отзывов возвращается insufficient_data
    empty_metrics = client.get(f"/api/v1/users/{mentor.id}/metrics")
    assert empty_metrics.status_code == 200
    empty_data = empty_metrics.json()
    assert empty_data["softSkills"]["status"] == "insufficient_data"
    assert empty_data["softSkills"]["value"] is None
    assert empty_data["karma"] == 0
    assert empty_data["hardSkills"] == []

    empty_skill = client.get(f"/api/v1/users/{mentor.id}/skills/{skill.id}/metrics")
    assert empty_skill.status_code == 200
    assert empty_skill.json()["status"] == "insufficient_data"
    assert empty_skill.json()["averageScore"] is None

    async def seed_sessions_and_reviews():
        s1 = Session(
            id=uuid4(),
            mentor_id=mentor.id,
            student_id=student1.id,
            skill_tag_id=skill.id,
            topic="Сессия 1",
            status="completed",
        )
        s2 = Session(
            id=uuid4(),
            mentor_id=mentor.id,
            student_id=student2.id,
            skill_tag_id=skill.id,
            topic="Сессия 2",
            status="completed",
        )
        s3 = Session(
            id=uuid4(),
            mentor_id=mentor.id,
            student_id=student1.id,
            skill_tag_id=skill.id,
            topic="Оспоренная сессия",
            status="under_review",
        )
        r1 = Review(id=uuid4(), session_id=s1.id, reviewer_id=student1.id, reviewee_id=mentor.id)
        r2 = Review(id=uuid4(), session_id=s2.id, reviewer_id=student2.id, reviewee_id=mentor.id)
        r3 = Review(id=uuid4(), session_id=s3.id, reviewer_id=student1.id, reviewee_id=mentor.id)
        scores = [
            # r1: knowledge=5, effectiveness=4, communication=5
            ReviewScore(review_id=r1.id, criterion_code="knowledge", value=5),
            ReviewScore(review_id=r1.id, criterion_code="effectiveness", value=4),
            ReviewScore(review_id=r1.id, criterion_code="communication", value=5),
            # r2: knowledge=4, effectiveness=5, communication=3
            ReviewScore(review_id=r2.id, criterion_code="knowledge", value=4),
            ReviewScore(review_id=r2.id, criterion_code="effectiveness", value=5),
            ReviewScore(review_id=r2.id, criterion_code="communication", value=3),
            # r3 (under_review — не должен учитываться): все 1
            ReviewScore(review_id=r3.id, criterion_code="knowledge", value=1),
            ReviewScore(review_id=r3.id, criterion_code="effectiveness", value=1),
            ReviewScore(review_id=r3.id, criterion_code="communication", value=1),
        ]
        async with AsyncSessionLocal() as db:
            db.add_all([s1, s2, s3, r1, r2, r3, *scores])
            await db.flush()
            await metric_service.recalculate_mentor_metrics(mentor.id, skill.id, db)
            await db.commit()

    asyncio.run(seed_sessions_and_reviews())

    metrics_resp = client.get(f"/api/v1/users/{mentor.id}/metrics")
    assert metrics_resp.status_code == 200
    data = metrics_resp.json()
    assert data["completedSessionsCount"] == 2
    assert data["reviewsCount"] == 2
    assert data["softSkills"]["status"] == "available"
    assert data["softSkills"]["value"] == 4.0  # (5 + 3) / 2
    assert len(data["hardSkills"]) == 1
    hard = data["hardSkills"][0]
    assert hard["skillId"] == str(skill.id)
    assert hard["skillName"] == "FastAPI"
    assert hard["completedSessionsCount"] == 2
    assert hard["uniqueLearnersCount"] == 2
    assert hard["reviewsCount"] == 2
    assert hard["averageScore"] == 4.5  # (5 + 4 + 4 + 5) / 4
    assert hard["status"] == "available"

    skills_resp = client.get(f"/api/v1/users/{mentor.id}/skills")
    assert skills_resp.status_code == 200
    assert len(skills_resp.json()["items"]) == 1

    skill_detail = client.get(f"/api/v1/users/{mentor.id}/skills/{skill.id}/metrics")
    assert skill_detail.status_code == 200
    assert skill_detail.json()["averageScore"] == 4.5
