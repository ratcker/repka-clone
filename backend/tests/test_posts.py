import asyncio
from uuid import UUID, uuid4

import pytest

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.category import Category
from app.models.comment import Comment
from app.models.skill_tag import SkillTag
from app.repositories.user_repository import user_repository


@pytest.fixture
def post_api(client):
    async def seed():
        category = Category(id=uuid4(), name="Программирование")
        other_category = Category(id=uuid4(), name="Математика")
        skill = SkillTag(id=uuid4(), category=category, name="Python")
        async with AsyncSessionLocal() as session:
            author = await user_repository.create(
                "member@example.com", "unused", "Участник", session=session
            )
            session.add_all([category, other_category, skill])
            await session.commit()
        return author, category, other_category, skill

    author, category, other_category, skill = asyncio.run(seed())
    headers = {"Authorization": f"Bearer {create_access_token(author.id)}"}
    payload = {
        "categoryId": str(category.id),
        "skillId": str(skill.id),
        "title": "Асинхронность",
        "content": "Вопрос о проектах",
    }
    return client, headers, payload, author, other_category


def test_create_and_read_post(post_api):
    client, headers, payload, author, _ = post_api
    created = client.post("/api/v1/posts", json=payload, headers=headers)
    assert created.status_code == 201
    post = created.json()
    assert post["author"] == {"id": str(author.id), "displayName": "Участник", "avatarUrl": None}
    assert post["commentsCount"] == 0
    detail = client.get(f"/api/v1/posts/{post['id']}")
    assert detail.status_code == 200
    assert detail.json()["author"] == post["author"]
    assert detail.json()["category"]["id"] == payload["categoryId"]
    assert detail.json()["tags"][0]["id"] == payload["skillId"]
    assert client.get(f"/api/v1/posts/{uuid4()}").status_code == 404


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"categoryId": str(uuid4())}, 404, "CATEGORY_NOT_FOUND"),
        ({"skillId": str(uuid4())}, 404, "SKILL_NOT_FOUND"),
        ({"title": " "}, 400, "VALIDATION_ERROR"),
        ({"title": "x" * 256}, 400, "VALIDATION_ERROR"),
        ({"content": ""}, 400, "VALIDATION_ERROR"),
    ],
)
def test_create_post_errors(post_api, changes, status, code):
    client, headers, payload, _, _ = post_api
    response = client.post("/api/v1/posts", json={**payload, **changes}, headers=headers)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_create_post_requires_auth_and_matching_category(post_api):
    client, headers, payload, _, other_category = post_api
    assert client.post("/api/v1/posts", json=payload).status_code == 401
    response = client.post(
        "/api/v1/posts", json={**payload, "categoryId": str(other_category.id)}, headers=headers
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SKILL_CATEGORY_MISMATCH"


def test_list_filters_and_pagination(post_api):
    client, headers, payload, author, other_category = post_api
    first = client.post("/api/v1/posts", json=payload, headers=headers).json()
    second = client.post(
        "/api/v1/posts",
        json={**payload, "title": "Дроби", "categoryId": str(other_category.id), "skillId": None},
        headers=headers,
    ).json()
    for params, expected in [
        ({"categoryId": payload["categoryId"]}, [first]),
        ({"skillId": payload["skillId"]}, [first]),
        ({"authorId": str(author.id)}, [second, first]),
        ({"authorId": str(uuid4())}, []),
        ({"search": "PYTHON"}, [first]),
        ({"search": "участник"}, [second, first]),
    ]:
        response = client.get("/api/v1/posts", params=params)
        assert response.status_code == 200
        assert response.json()["items"] == expected

    assert client.get("/api/v1/posts", params={"search": "%"}).json()["items"] == []

    page = client.get("/api/v1/posts", params={"limit": 1}).json()
    assert page["items"] == [second]
    assert page["page"]["nextCursor"] == second["id"]
    rest = client.get("/api/v1/posts", params={"limit": 1, "cursor": second["id"]}).json()
    assert rest["items"] == [first]
    assert rest["page"]["nextCursor"] is None
    for cursor in (str(uuid4()), "invalid"):
        assert client.get("/api/v1/posts", params={"cursor": cursor}).status_code == 400


def test_feed_counts_only_published_comments_from_database(post_api):
    client, headers, payload, author, _ = post_api
    created = client.post("/api/v1/posts", json=payload, headers=headers)
    assert created.status_code == 201
    post_id = created.json()["id"]

    async def seed_comments():
        async with AsyncSessionLocal() as session:
            session.add_all(
                [
                    Comment(post_id=UUID(post_id), author_id=author.id, content="Виден"),
                    Comment(
                        post_id=UUID(post_id),
                        author_id=author.id,
                        content="Скрыт",
                        status="deleted",
                    ),
                ]
            )
            await session.commit()

    asyncio.run(seed_comments())
    assert client.get("/api/v1/posts").json()["items"][0]["commentsCount"] == 1
    assert client.get(f"/api/v1/posts/{post_id}").json()["commentsCount"] == 1


def test_update_and_delete_post_requires_author(post_api):
    client, headers, payload, _, _ = post_api
    created = client.post("/api/v1/posts", json=payload, headers=headers)
    assert created.status_code == 201
    post_id = created.json()["id"]

    async def create_stranger_token():
        async with AsyncSessionLocal() as session:
            stranger = await user_repository.create(
                "stranger_post@example.com",
                "unused",
                "Посторонний",
                session=session,
            )
            await session.commit()
            return create_access_token(stranger.id)

    stranger_headers = {"Authorization": f"Bearer {asyncio.run(create_stranger_token())}"}

    assert (
        client.patch(
            f"/api/v1/posts/{post_id}",
            json={"title": "Чужое редактирование"},
            headers=stranger_headers,
        ).status_code
        == 403
    )
    updated = client.patch(
        f"/api/v1/posts/{post_id}",
        json={"title": "Новый заголовок", "content": "Новый текст"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Новый заголовок"
    assert updated.json()["content"] == "Новый текст"

    assert client.delete(f"/api/v1/posts/{post_id}", headers=stranger_headers).status_code == 403
    assert client.delete(f"/api/v1/posts/{post_id}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/posts/{post_id}").status_code == 404
    assert client.get("/api/v1/posts").json()["items"] == []
