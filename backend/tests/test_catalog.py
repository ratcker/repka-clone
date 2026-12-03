"""Интеграционные тесты каталога категорий, навыков и постов хаба."""

import asyncio
from uuid import uuid4

from app.core.database import AsyncSessionLocal
from app.models.category import Category
from app.models.hub_post import HubPost
from app.models.skill_tag import SkillTag
from app.repositories.user_repository import user_repository


def test_categories_skills_and_category_posts(client):
    async def seed():
        async with AsyncSessionLocal() as db:
            author = await user_repository.create(
                "catalog_author@example.com",
                "unused",
                "Автор",
                session=db,
            )
            cat_prog = Category(id=uuid4(), name="Программирование", description="Код")
            cat_math = Category(id=uuid4(), name="Математика", description="Матан")
            skill_py = SkillTag(id=uuid4(), category_id=cat_prog.id, name="Python")
            skill_sql = SkillTag(id=uuid4(), category_id=cat_prog.id, name="SQL")
            skill_hidden = SkillTag(
                id=uuid4(),
                category_id=cat_prog.id,
                name="Скрытый",
                status="hidden",
            )
            skill_alg = SkillTag(id=uuid4(), category_id=cat_math.id, name="Алгебра")
            post_prog = HubPost(
                id=uuid4(),
                author_id=author.id,
                category_id=cat_prog.id,
                skill_id=skill_py.id,
                title="Вопрос по Python",
                content="Текст",
            )
            post_math = HubPost(
                id=uuid4(),
                author_id=author.id,
                category_id=cat_math.id,
                skill_id=skill_alg.id,
                title="Вопрос по Алгебре",
                content="Текст",
            )
            db.add_all(
                [
                    cat_prog,
                    cat_math,
                    skill_py,
                    skill_sql,
                    skill_hidden,
                    skill_alg,
                    post_prog,
                    post_math,
                ]
            )
            await db.commit()
            return cat_prog.id, skill_py.id, skill_hidden.id, post_prog.id

    cat_prog_id, skill_py_id, skill_hidden_id, post_prog_id = asyncio.run(seed())

    cats = client.get("/api/v1/categories")
    assert cats.status_code == 200
    assert len(cats.json()) == 2

    cat_detail = client.get(f"/api/v1/categories/{cat_prog_id}")
    assert cat_detail.status_code == 200
    assert cat_detail.json()["name"] == "Программирование"
    assert client.get(f"/api/v1/categories/{uuid4()}").status_code == 404

    skills_page1 = client.get(f"/api/v1/skills?categoryId={cat_prog_id}&limit=1")
    assert skills_page1.status_code == 200
    assert len(skills_page1.json()["items"]) == 1
    next_cursor = skills_page1.json()["page"]["nextCursor"]
    assert next_cursor is not None

    skills_page2 = client.get(
        f"/api/v1/skills?categoryId={cat_prog_id}&limit=1&cursor={next_cursor}"
    )
    assert skills_page2.status_code == 200
    assert len(skills_page2.json()["items"]) == 1
    assert skills_page2.json()["page"]["nextCursor"] is None

    search_resp = client.get("/api/v1/skills?query=pyth")
    assert search_resp.status_code == 200
    assert [item["name"] for item in search_resp.json()["items"]] == ["Python"]

    skill_detail = client.get(f"/api/v1/skills/{skill_py_id}")
    assert skill_detail.status_code == 200
    assert skill_detail.json()["category"]["id"] == str(cat_prog_id)
    assert client.get(f"/api/v1/skills/{skill_hidden_id}").status_code == 404

    cat_posts = client.get(f"/api/v1/categories/{cat_prog_id}/posts")
    assert cat_posts.status_code == 200
    assert [item["id"] for item in cat_posts.json()["items"]] == [str(post_prog_id)]
    assert client.get(f"/api/v1/categories/{uuid4()}/posts").status_code == 404
